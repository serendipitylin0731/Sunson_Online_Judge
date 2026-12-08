"""题目验收桌面窗口。"""
import ctypes
from ctypes import wintypes
from pathlib import Path
from queue import Empty, Queue
import sys
from threading import Thread
import tkinter as tk
from tkinter import filedialog, ttk

from .inspect_files import Finding, IMPORT_OPTIONS, Report, STATUS_LABELS, inspect_files

BACKGROUND = '#f1f5f9'
PANEL = '#ffffff'
INK = '#10253a'
MUTED = '#4b637b'
ACCENT = '#1458b0'
HEADER = '#132c45'
COLORS = {'pass': '#146139', 'draft': '#835620', 'error': '#a12839', 'note': MUTED}


def _work_area(root):
    if sys.platform == 'win32':
        area = wintypes.RECT()
        spi_get_work_area = 0x0030
        if ctypes.windll.user32.SystemParametersInfoW(spi_get_work_area, 0, ctypes.byref(area), 0):
            return area.right - area.left, area.bottom - area.top
    return root.winfo_screenwidth(), root.winfo_screenheight()


def _color_native_caption(root):
    if sys.platform != 'win32':
        return False
    root.update_idletasks()
    # Tk exposes the native window wrapper through wm frame.
    frame = wintypes.HWND(int(root.wm_frame(), 0))
    set_attribute = ctypes.windll.dwmapi.DwmSetWindowAttribute
    caption_color = 35  # DWMWA_CAPTION_COLOR (Windows 11)
    text_color = 36     # DWMWA_TEXT_COLOR
    background = wintypes.DWORD(int.from_bytes(bytes.fromhex(HEADER[1:]), 'little'))
    foreground = wintypes.DWORD(0xffffff)
    if set_attribute(frame, caption_color, ctypes.byref(background), ctypes.sizeof(background)) != 0:
        return False
    set_attribute(frame, text_color, ctypes.byref(foreground), ctypes.sizeof(foreground))
    return True


class InspectorWindow:
    def __init__(self, root, initial_file=''):
        self.root = root
        self.scale = root.winfo_fpixels('1i') / 96
        self.messages = Queue()
        self.report = None
        self.busy = False
        self.primary = tk.StringVar(value=initial_file)
        self.companion = tk.StringVar()
        self.python = tk.StringVar()
        self.mode = tk.StringVar(value=next(iter(IMPORT_OPTIONS)))
        self.status = tk.StringVar(value='等待选择题目')
        self.counts = {key: tk.StringVar(value=f'{label}  0') for key, label in STATUS_LABELS.items()}
        self._configure()
        self._build(_color_native_caption(root))
        self.primary.trace_add('write', self._update_companion)
        self.mode.trace_add('write', self._update_companion)
        self._update_companion()
        root.protocol('WM_DELETE_WINDOW', self._close)

    def _px(self, size):
        return round(size * self.scale)

    def _configure(self):
        self.root.title('题目验收工具')
        px = self._px
        work_width, work_height = _work_area(self.root)
        width = min(px(920), work_width - px(32))
        height = min(px(710), work_height - px(54))
        self.root.geometry(f'{width}x{height}')
        self.root.minsize(min(px(715), width), min(px(555), height))
        self.root.configure(bg=BACKGROUND)
        font = ('Microsoft YaHei UI', 11)
        self.root.option_add('*Font', font)
        style = ttk.Style(self.root)
        style.theme_use('clam')
        style.configure('.', font=font)
        style.configure('Surface.TFrame', background=PANEL)
        style.configure('Surface.TLabel', background=PANEL, foreground=INK)
        style.configure('Muted.TLabel', background=PANEL, foreground=MUTED)
        style.configure('Primary.TButton', background=ACCENT, foreground='white', padding=(px(24), px(7)))
        style.map('Primary.TButton', background=[('disabled', '#dce6f0'), ('active', '#10468b')],
                  foreground=[('disabled', MUTED)])
        style.configure('TButton', padding=(px(10), px(5)), foreground=INK)
        style.configure('TEntry', padding=px(5))
        style.configure('TCombobox', padding=px(5), arrowsize=px(14))
        style.configure('Vertical.TScrollbar', arrowsize=px(13))
        style.configure('Treeview', rowheight=px(30), fieldbackground=PANEL, background=PANEL, foreground=INK)
        style.configure('Treeview.Heading', padding=(px(8), px(5)), background='#e9f0f7', foreground=INK)
        style.map('Treeview', background=[('selected', '#d9e9fb')], foreground=[('selected', INK)])
        style.configure('Horizontal.TProgressbar', background=ACCENT)

    def _build(self, tinted_caption):
        px = self._px
        header_bg, header_fg = (HEADER, '#d8e7f6') if tinted_caption else (BACKGROUND, MUTED)
        top = tk.Frame(self.root, background=header_bg, padx=px(20), pady=px(8))
        top.pack(fill='x')
        tk.Label(top, text='检查题面和数据包，在本机运行标程。', bg=header_bg, fg=header_fg).pack(anchor='w')

        content = tk.Frame(self.root, background=BACKGROUND, padx=px(18), pady=px(11))
        content.pack(fill='both', expand=True)
        form = ttk.Frame(content, style='Surface.TFrame', padding=(px(16), px(10)))
        form.pack(fill='x')
        form.columnconfigure(1, weight=1)
        ttk.Label(form, text='导入方式', style='Surface.TLabel').grid(row=0, column=0, sticky='w', padx=(0, px(12)))
        mode = ttk.Combobox(form, textvariable=self.mode, values=tuple(IMPORT_OPTIONS), state='readonly', width=33)
        mode.grid(row=0, column=1, sticky='w', pady=(0, px(4)))
        self.fields = [mode]
        self.fields.extend(self._path_row(form, 1, '题面或题目包', self.primary,
                                         [('Markdown 或压缩包', '*.md *.zip *.rar'), ('所有文件', '*')]))
        self.data_controls = self._path_row(form, 2, '配套数据包', self.companion,
                                            [('ZIP / RAR', '*.zip *.rar')])
        self.fields.extend(self.data_controls)
        self.fields.extend(self._path_row(form, 3, 'Python（可选）', self.python,
                                         [('Python 程序', '*.exe'), ('所有文件', '*')]))
        ttk.Label(form, text='分开导入时选 .md 和配套数据包。Python 留空使用内置解释器。',
                  style='Muted.TLabel').grid(row=4, column=0, columnspan=3, sticky='w', pady=(px(5), 0))

        action = ttk.Frame(content, style='Surface.TFrame', padding=(px(16), 0, px(16), px(8)))
        action.pack(fill='x')
        action.columnconfigure(0, weight=1)
        ttk.Label(action, textvariable=self.status, style='Muted.TLabel').grid(row=0, column=0, sticky='w')
        self.progress = ttk.Progressbar(action, length=px(110), mode='indeterminate')
        self.progress.grid(row=0, column=1, padx=px(12))
        self.start_button = ttk.Button(action, style='Primary.TButton', text='开始检查', command=self.start)
        self.start_button.grid(row=0, column=2)
        self.progress.grid_remove()

        result = ttk.Frame(content, style='Surface.TFrame', padding=(px(16), px(10)))
        result.pack(fill='both', expand=True, pady=(px(10), 0))
        result.columnconfigure(0, weight=1)
        result.rowconfigure(1, weight=3, minsize=px(72))
        result.rowconfigure(2, weight=1, minsize=px(32))
        summary = ttk.Frame(result, style='Surface.TFrame')
        summary.grid(row=0, column=0, sticky='ew', pady=(0, px(6)))
        for key, variable in self.counts.items():
            label = ttk.Label(summary, textvariable=variable, style='Surface.TLabel', foreground=COLORS[key])
            label.pack(side='left', padx=(0, px(22)))
        self.copy_button = ttk.Button(summary, text='复制报告', command=self._copy, state='disabled')
        self.copy_button.pack(side='right')

        table = ttk.Frame(result, style='Surface.TFrame')
        table.grid(row=1, column=0, sticky='nsew')
        self.tree = ttk.Treeview(table, columns=('title', 'status', 'summary'), show='headings',
                                 selectmode='browse', height=2)
        for key, label, width in (('title', '题目或文件', 222), ('status', '结果', 88), ('summary', '检查反馈', 390)):
            self.tree.heading(key, text=label, anchor='w')
            self.tree.column(key, width=px(width), minwidth=px(70), stretch=key != 'status')
        for status, color in COLORS.items():
            self.tree.tag_configure(status, foreground=color)
        self.tree.bind('<<TreeviewSelect>>', self._show_selected)
        scroll = ttk.Scrollbar(table, command=self.tree.yview)
        scroll.pack(side='right', fill='y')
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(fill='both', expand=True)

        details = ttk.Frame(result, style='Surface.TFrame')
        details.grid(row=2, column=0, sticky='nsew', pady=(px(7), 0))
        self.details = tk.Text(details, height=2, wrap='word', background='#f4f8fc', foreground=INK,
                               padx=px(10), pady=px(5), relief='flat', state='disabled')
        scroll = ttk.Scrollbar(details, command=self.details.yview)
        scroll.pack(side='right', fill='y')
        self.details.configure(yscrollcommand=scroll.set)
        self.details.pack(fill='both', expand=True)
        self._detail_text('检查完成后点击任一结果，查看完整反馈。请只检查自己信任的 main.py。')

    def _path_row(self, form, row, label, value, filetypes):
        px = self._px
        ttk.Label(form, text=label, style='Surface.TLabel').grid(row=row, column=0, sticky='w', padx=(0, px(12)))
        entry = ttk.Entry(form, textvariable=value)
        entry.grid(row=row, column=1, sticky='ew', pady=px(3))

        def browse():
            path = filedialog.askopenfilename(parent=self.root, title=f'选择{label}', filetypes=filetypes)
            if path:
                value.set(path)

        button = ttk.Button(form, text='浏览…', command=browse)
        button.grid(row=row, column=2, padx=(px(8), 0))
        return entry, button

    def _update_companion(self, *_):
        suffix = Path(self.primary.get().strip()).suffix.lower()
        enabled = not self.busy and suffix not in ('.zip', '.rar') and self.mode.get() != '批量题目包'
        for control in self.data_controls:
            control.state(['!disabled' if enabled else 'disabled'])
        if not self.busy and not enabled:
            self.companion.set('')

    def start(self):
        if self.busy:
            return
        primary = self.primary.get().strip()
        companion = self.companion.get().strip()
        python = self.python.get().strip()
        mode, kind = IMPORT_OPTIONS[self.mode.get()]
        self.busy = True
        for control in (*self.fields, self.start_button, self.copy_button):
            control.state(['disabled'])
        self.status.set('正在读取所选文件…')
        self._detail_text('验收进行中。')
        self.tree.delete(*self.tree.get_children())
        for key, variable in self.counts.items():
            variable.set(f'{STATUS_LABELS[key]}  0')
        self.report = None
        self.progress.grid()
        self.progress.start(12)

        def work():
            try:
                report = inspect_files(primary, companion, mode=mode, kind=kind, python=python,
                                       progress=lambda i, total, name: self.messages.put(('progress', (i, total, name))))
            except Exception as exc:
                report = Report([Finding(Path(primary).name or '题目文件', 'error', f'检查未能完成：{exc}')])
            self.messages.put(('complete', report))

        Thread(target=work, daemon=True).start()
        self.root.after(80, self._poll)

    def _poll(self):
        while True:
            try:
                event, value = self.messages.get_nowait()
            except Empty:
                self.root.after(80, self._poll)
                return
            if event == 'complete':
                self._show_report(value)
                return
            index, total, filename = value
            ellipsis = '…' if len(filename) > 35 else ''
            self.status.set(f'正在检查 {index}/{total}   {filename[:35]}{ellipsis}')

    def _show_report(self, report):
        self.report = report
        self.busy = False
        self.progress.stop()
        self.progress.grid_remove()
        for control in (*self.fields, self.start_button, self.copy_button):
            control.state(['!disabled'])
        self._update_companion()
        self.status.set('检查完成')
        for key, count in report.counts.items():
            self.counts[key].set(f'{STATUS_LABELS[key]}  {count}')
        for index, finding in enumerate(report.findings):
            self.tree.insert('', 'end', iid=str(index), tags=(finding.status,),
                             values=(finding.title, STATUS_LABELS[finding.status], finding.reason.split('\n')[0]))
        index = next((index for index, row in enumerate(report.findings) if row.status == 'error'), 0)
        self.tree.selection_set(str(index))
        self.tree.see(str(index))
        self._show_selected()

    def _show_selected(self, _event=None):
        selected = self.tree.selection()
        if selected and self.report:
            finding = self.report.findings[int(selected[0])]
            self._detail_text(f'{finding.title} · {STATUS_LABELS[finding.status]}\n{finding.reason}')

    def _detail_text(self, text):
        self.details.configure(state='normal')
        self.details.delete('1.0', 'end')
        self.details.insert('1.0', text)
        self.details.configure(state='disabled')

    def _copy(self):
        if self.report:
            self.root.clipboard_clear()
            self.root.clipboard_append(self.report.as_text())
            self.status.set('报告已复制')

    def _close(self):
        if self.busy:
            self.status.set('请等待当前检查完成')
            return
        self.root.destroy()


def open_window(initial_file=''):
    if sys.platform == 'win32':
        # Tk 8.6 selects its font scale during creation of the first window.
        ctypes.windll.user32.SetProcessDPIAware()
    root = tk.Tk()
    root.withdraw()
    InspectorWindow(root, initial_file)
    root.deiconify()
    root.mainloop()
