"""题目验收桌面窗口。"""
import ctypes
from ctypes import wintypes
from pathlib import Path
from queue import Empty, Queue
import sys
from threading import Thread
import tkinter as tk
from tkinter import filedialog, font as tkfont, ttk

from .inspect_files import Finding, IMPORT_OPTIONS, Report, STATUS_LABELS, inspect_files

BACKGROUND = '#edf2f8'
PANEL = '#ffffff'
FIELD = '#f8fafd'
LINE = '#d7e3f0'
INK = '#132941'
MUTED = '#536980'
ACCENT = '#2057cc'
HEADER = '#102743'
STATUSES = {
    'pass': ('#146244', '#e9f7ef'),
    'draft': ('#8b5015', '#fff3de'),
    'error': ('#a62440', '#fdecf0'),
    'note': ('#345fa3', '#edf3ff'),
}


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
        self.progress_item = None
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
        width = min(px(940), work_width - px(32))
        height = min(px(720), work_height - px(54))
        self.root.geometry(f'{width}x{height}')
        self.root.minsize(min(px(715), width), min(px(555), height))
        self.root.configure(bg=BACKGROUND)
        font = ('Microsoft YaHei UI', 10)
        self.root.option_add('*Font', font)
        self.root.option_add('*TCombobox*Listbox.background', PANEL)
        self.root.option_add('*TCombobox*Listbox.foreground', INK)
        self.root.option_add('*TCombobox*Listbox.selectBackground', '#e1ecff')
        self.root.option_add('*TCombobox*Listbox.selectForeground', INK)
        style = ttk.Style(self.root)
        style.theme_use('clam')
        style.configure('.', font=font, bordercolor=LINE, background=PANEL, foreground=INK,
                        lightcolor=PANEL, darkcolor=PANEL, selectbackground='#e1ecff', selectforeground=INK)
        style.configure('Surface.TFrame', background=PANEL)
        style.configure('Surface.TLabel', background=PANEL, foreground=INK)
        style.configure('Muted.TLabel', background=PANEL, foreground=MUTED)
        style.configure('Section.TLabel', background=PANEL, foreground=INK, font=('Microsoft YaHei UI', 12, 'bold'))

        style.configure('TButton', background='#eef4fd', relief='flat', padding=(px(12), px(4)), focuscolor=ACCENT)
        style.map('TButton', background=[('disabled', '#f2f5f9'), ('pressed', '#d6e5fc'), ('active', '#e2edff')],
                  bordercolor=[('focus', ACCENT)], foreground=[('disabled', '#788b9f')])
        style.configure('Primary.TButton', background=ACCENT, bordercolor=ACCENT, foreground='white',
                        font=('Microsoft YaHei UI', 10, 'bold'), padding=(px(22), px(6)), focuscolor='white')
        primary_colors = [('disabled', '#dce7fa'), ('pressed', '#143d99'), ('active', '#194ab4')]
        style.map('Primary.TButton', background=primary_colors, bordercolor=primary_colors,
                  lightcolor=primary_colors, darkcolor=primary_colors, foreground=[('disabled', MUTED)])
        style.configure('Primary.TButton', lightcolor=ACCENT, darkcolor=ACCENT)

        for entry_style in ('TEntry', 'TCombobox'):
            style.configure(entry_style, padding=(px(8), px(4)), fieldbackground=FIELD,
                            lightcolor=FIELD, darkcolor=FIELD, insertcolor=INK)
            style.map(entry_style, fieldbackground=[('disabled', '#eff3f7'), ('readonly', FIELD)],
                      bordercolor=[('focus', ACCENT)], foreground=[('disabled', '#788b9f')])
        style.configure('TCombobox', background=FIELD, arrowsize=px(13), arrowcolor=MUTED)

        style.configure('Vertical.TScrollbar', arrowsize=px(12), background='#d2deec', troughcolor='#f0f4f9',
                        arrowcolor=MUTED, lightcolor='#d2deec', darkcolor='#d2deec', relief='flat')
        style.map('Vertical.TScrollbar', background=[('active', '#b2c5dc')])
        style.configure('Treeview', rowheight=px(28), fieldbackground=PANEL, background=PANEL, foreground=INK,
                        relief='flat')
        style.configure('Treeview.Heading', padding=(px(8), px(4)), background='#edf3fb', foreground=MUTED,
                        lightcolor='#edf3fb', darkcolor='#edf3fb', relief='flat', font=('Microsoft YaHei UI', 9, 'bold'))
        style.map('Treeview', background=[('selected', '#e1ecff')], foreground=[('selected', INK)])
        style.configure('Horizontal.TProgressbar', background=ACCENT, troughcolor='#e5edf8', lightcolor=ACCENT,
                        darkcolor=ACCENT, thickness=px(5))

    def _build(self, tinted_caption):
        px = self._px
        header_bg = HEADER if tinted_caption else BACKGROUND
        header_fg = PANEL if tinted_caption else INK
        top = tk.Frame(self.root, background=header_bg, padx=px(22), pady=px(9))
        top.pack(fill='x')
        mark = tk.Canvas(top, width=px(35), height=px(35), bg=header_bg, highlightthickness=0)
        mark.pack(side='left', padx=(0, px(10)))
        mark.create_oval(px(1), px(1), px(34), px(34), fill='#1e4663', outline='')
        mark.create_line(px(10), px(18), px(15), px(23), px(25), px(12),
                         fill='#a6e9df', width=px(2), capstyle='round', joinstyle='round')
        tk.Label(top, text='离线验收', bg=header_bg, fg=header_fg,
                 font=('Microsoft YaHei UI', 15, 'bold')).pack(side='left')
        tk.Label(top, text='检查题面、数据包与标程', bg=header_bg, fg='#bed2e8' if tinted_caption else MUTED,
                 font=('Microsoft YaHei UI', 10)).pack(side='left', padx=(px(14), 0))

        content = tk.Frame(self.root, background=BACKGROUND, padx=px(20), pady=px(12))
        content.pack(fill='both', expand=True)

        files = tk.Frame(content, background=PANEL, highlightbackground=LINE, highlightthickness=1)
        files.pack(fill='x')
        form = ttk.Frame(files, style='Surface.TFrame', padding=(px(16), px(10)))
        form.pack(fill='both')
        form.columnconfigure(1, weight=1)
        toolbar = ttk.Frame(form, style='Surface.TFrame')
        toolbar.grid(row=0, column=0, columnspan=3, sticky='ew', pady=(0, px(7)))
        ttk.Label(toolbar, text='验收文件', style='Section.TLabel').pack(side='left')
        mode = ttk.Combobox(toolbar, textvariable=self.mode, values=tuple(IMPORT_OPTIONS), state='readonly', width=29)
        mode.pack(side='right')
        ttk.Label(toolbar, text='导入方式', style='Muted.TLabel').pack(side='right', padx=(0, px(9)))
        self.fields = [mode]
        self.fields.extend(self._path_row(form, 1, '题面或题目包', self.primary,
                                         [('Markdown 或压缩包', '*.md *.zip *.rar'), ('所有文件', '*')],
                                         '选择文件…'))
        self.data_controls = self._path_row(form, 2, '配套数据包', self.companion,
                                            [('ZIP / RAR', '*.zip *.rar')], '选择数据…')
        self.fields.extend(self.data_controls)
        self.fields.extend(self._path_row(form, 3, 'Python（可选）', self.python,
                                         [('Python 程序', '*.exe'), ('所有文件', '*')], '选择程序…'))

        action = ttk.Frame(form, style='Surface.TFrame')
        action.grid(row=4, column=0, columnspan=3, sticky='ew', pady=(px(8), 0))
        action.columnconfigure(0, weight=1)
        self.status_label = ttk.Label(action, textvariable=self.status, style='Muted.TLabel', anchor='w', width=1)
        self.status_label.grid(row=0, column=0, sticky='ew', padx=(0, px(8)))
        self.status_font = tkfont.Font(root=self.root, font=ttk.Style(self.root).lookup('Muted.TLabel', 'font'))
        self.status_label.bind('<Configure>', self._show_progress)
        self.progress = ttk.Progressbar(action, length=px(80), mode='indeterminate')
        self.progress.grid(row=0, column=1, padx=(0, px(10)))
        self.start_button = ttk.Button(action, style='Primary.TButton', text='开始检查', command=self.start)
        self.start_button.grid(row=0, column=2)
        self.progress.grid_remove()

        report = tk.Frame(content, background=PANEL, highlightbackground=LINE, highlightthickness=1)
        report.pack(fill='both', expand=True, pady=(px(11), 0))
        result = ttk.Frame(report, style='Surface.TFrame', padding=(px(16), px(10)))
        result.pack(fill='both', expand=True)
        result.columnconfigure(0, weight=1)
        result.rowconfigure(1, weight=3, minsize=px(66))
        result.rowconfigure(2, weight=1, minsize=px(32))
        summary = ttk.Frame(result, style='Surface.TFrame')
        summary.grid(row=0, column=0, sticky='ew', pady=(0, px(7)))
        ttk.Label(summary, text='检查结果', style='Section.TLabel').pack(side='left', padx=(0, px(13)))
        for key, variable in self.counts.items():
            foreground, background = STATUSES[key]
            label = tk.Label(summary, textvariable=variable, bg=background, fg=foreground,
                             font=('Microsoft YaHei UI', 9, 'bold'), padx=px(8), pady=px(3))
            label.pack(side='left', padx=(0, px(6)))
        self.copy_button = ttk.Button(summary, text='复制报告', command=self._copy, state='disabled')
        self.copy_button.pack(side='right')

        table = ttk.Frame(result, style='Surface.TFrame')
        table.grid(row=1, column=0, sticky='nsew')
        self.tree = ttk.Treeview(table, columns=('title', 'status', 'summary'), show='headings',
                                 selectmode='browse', height=2)
        for key, label, width in (('title', '题目或文件', 222), ('status', '结果', 88), ('summary', '检查反馈', 390)):
            self.tree.heading(key, text=label, anchor='w')
            self.tree.column(key, width=px(width), minwidth=px(70), stretch=key != 'status')
        for status, (color, _) in STATUSES.items():
            self.tree.tag_configure(status, foreground=color)
        self.tree.tag_configure('alternate', background='#f7faff')
        self.tree.bind('<<TreeviewSelect>>', self._show_selected)
        scroll = ttk.Scrollbar(table, command=self.tree.yview)
        scroll.pack(side='right', fill='y')
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(fill='both', expand=True)

        details = tk.Frame(result, background=FIELD, highlightbackground=LINE, highlightthickness=1)
        details.grid(row=2, column=0, sticky='nsew', pady=(px(7), 0))
        self.details = tk.Text(details, height=2, wrap='word', background=FIELD, foreground=INK,
                               padx=px(10), pady=px(5), relief='flat', state='disabled')
        scroll = ttk.Scrollbar(details, command=self.details.yview)
        scroll.pack(side='right', fill='y')
        self.details.configure(yscrollcommand=scroll.set)
        self.details.pack(fill='both', expand=True)
        self._detail_text('分开导入时选择 Markdown 题面与配套 ZIP/RAR，Python 可留空。\n检查后选中一行即可查看详情。请只运行可信题目包中的 main.py。')

    def _path_row(self, form, row, label, value, filetypes, button_text):
        px = self._px
        ttk.Label(form, text=label, style='Surface.TLabel').grid(row=row, column=0, sticky='w', padx=(0, px(12)))
        entry = ttk.Entry(form, textvariable=value)
        entry.grid(row=row, column=1, sticky='ew', pady=px(2))

        def browse():
            path = filedialog.askopenfilename(parent=self.root, title=f'选择{label}', filetypes=filetypes)
            if path:
                value.set(path)

        button = ttk.Button(form, text=button_text, command=browse, width=12)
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
            self.progress_item = value
            self._show_progress()

    def _show_progress(self, _event=None):
        if self.progress_item is None:
            return
        index, total, filename = self.progress_item
        prefix = f'正在检查 {index}/{total}'
        width = self.status_label.winfo_width() - self._px(4)
        name = filename[:35]
        while name:
            caption = f'{prefix}   {name}{"…" if name != filename else ""}'
            if self.status_font.measure(caption) <= width:
                self.status.set(caption)
                return
            name = name[:-1]
        self.status.set(prefix)

    def _show_report(self, report):
        self.report = report
        self.busy = False
        self.progress_item = None
        self.progress.stop()
        self.progress.grid_remove()
        for control in (*self.fields, self.start_button, self.copy_button):
            control.state(['!disabled'])
        self._update_companion()
        self.status.set('检查完成')
        for key, count in report.counts.items():
            self.counts[key].set(f'{STATUS_LABELS[key]}  {count}')
        for index, finding in enumerate(report.findings):
            tags = (finding.status, 'alternate') if index % 2 else (finding.status,)
            self.tree.insert('', 'end', iid=str(index), tags=tags,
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
