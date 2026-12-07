# -*- coding: utf-8 -*-
"""不用启动 OJ 服务，按实际导入规则检查题目和标程。"""
import argparse
import json
import queue
import sys
import threading
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))

from oj import problem_import

KIND_LABELS = {
    'standard': '普通编程题',
    'fill_tests': '代码填空 · 测试点计分',
    'fill_blanks': '代码填空 · 按空计分',
}
IMPORT_OPTIONS = {
    '自动识别': (None, None),
    **{f'单题 · {label}': ('single', kind) for kind, label in KIND_LABELS.items()},
    '批量导入': ('batch', None),
}


def _read_upload(filename, *, companion=False):
    path = Path(filename).expanduser()
    suffix = path.suffix.lower()
    if suffix == '.md' and not companion:
        limit = problem_import.MAX_MARKDOWN_BYTES
    elif suffix in problem_import.ARCHIVE_SUFFIXES:
        limit = problem_import.MAX_ARCHIVE_BYTES
    else:
        raise problem_import.ImportProblem('请选择 .zip 或 .rar 数据包' if companion else '请选择 .md、.zip 或 .rar 题目文件')
    with path.open('rb') as stream:
        content = stream.read(limit + 1)
    if not 0 < len(content) <= limit:
        raise problem_import.ImportProblem(f'「{path.name}」须有内容且不超过 {limit // (1024 * 1024)} MB')
    return path.name, content


def check_files(filename, data_filename='', *, mode=None, kind=None, python=None):
    if not filename:
        return False, '请选择一个题面或题目包。'
    try:
        if python:
            python_path = Path(python).expanduser().resolve()
            if not python_path.is_file():
                raise problem_import.ImportProblem('找不到指定的评测 Python，请选择解释器文件')
            python = str(python_path)
        name, content = _read_upload(filename)
        companion = _read_upload(data_filename, companion=True) if data_filename else None
        if kind and mode is None:
            mode = 'single'
        prepared, issues, total = problem_import.prepare_problems(
            name, content, companion=companion, mode=mode, expected_kind=kind, python=python or sys.executable)
    except (OSError, problem_import.ImportProblem) as exc:
        return False, f'检查未通过\n{exc}'

    failed = total - len(prepared)
    lines = [f'共检查 {total} 道题，通过导入检查 {len(prepared)} 道，失败 {failed} 道。', '']
    for _, problem, cases in prepared:
        title = problem['title']
        if problem['score_mode'] == 'blanks':
            count = len(json.loads(problem['blank_keys']))
            lines.append(f'[通过] {title} · 按空计分 · {count} 个填空的答案文件可导入')
        elif cases:
            count = sum(bool(s['input'] or s['output']) for s in json.loads(problem['samples']))
            lines.append(f'[AC] {title} · 标程通过 {len(cases)} 个测试点、{count} 组样例')
        else:
            lines.append(f'[待补数据] {title} · 题面可导入，补齐测试点和 main.py 后可评测')
    for issue in issues:
        label = '失败' if issue['kind'] == 'error' else '提醒'
        lines.append(f'[{label}] {issue["title"]} · {issue["reason"]}')
    return not failed, '\n'.join(lines)


def open_checker():
    import tkinter as tk
    from tkinter import filedialog, ttk

    root = tk.Tk()
    root.title('星火 OJ 本地验题')
    root.geometry('760x500')
    root.minsize(640, 420)
    frame = ttk.Frame(root, padding=18)
    frame.pack(fill='both', expand=True)
    frame.columnconfigure(1, weight=1)
    frame.rowconfigure(7, weight=1)
    ttk.Label(frame, text='本地验题', font=('Segoe UI', 16, 'bold')).grid(row=0, columnspan=3, sticky='w')
    ttk.Label(frame, text='检查 Markdown、数据包与标程。请只选择自己信任的 main.py。').grid(
        row=1, columnspan=3, sticky='w', pady=(4, 14))
    paths = [tk.StringVar() for _ in range(3)]
    for row, label, variable, types in (
        (2, '题面或题目包', paths[0], [('题目文件', '*.md *.zip *.rar'), ('所有文件', '*')]),
        (3, '配套数据包（选填）', paths[1], [('ZIP / RAR', '*.zip *.rar'), ('所有文件', '*')]),
        (4, '评测 Python（选填）', paths[2], [('所有文件', '*')]),
    ):
        ttk.Label(frame, text=label).grid(row=row, column=0, sticky='w', padx=(0, 10), pady=4)
        ttk.Entry(frame, textvariable=variable).grid(row=row, column=1, sticky='ew', pady=4)

        def choose(value=variable, filetypes=types):
            name = filedialog.askopenfilename(filetypes=filetypes, parent=root)
            if name:
                value.set(name)

        ttk.Button(frame, text='浏览…', command=choose).grid(row=row, column=2, padx=(8, 0), pady=4)

    ttk.Label(frame, text='导入方式').grid(row=5, column=0, sticky='w', padx=(0, 10), pady=4)
    import_option = ttk.Combobox(frame, values=tuple(IMPORT_OPTIONS), state='readonly')
    import_option.current(0)
    import_option.grid(row=5, column=1, columnspan=2, sticky='w', pady=4)
    ttk.Label(frame, text='分开上传 .md 时填写配套数据包。评测 Python 留空时使用启动本工具的环境。').grid(
        row=6, columnspan=3, sticky='w', pady=(4, 12))
    result_area = ttk.Frame(frame)
    result_area.grid(row=7, columnspan=3, sticky='nsew')
    result = tk.Text(result_area, wrap='word', height=10, padx=10, pady=8, state='disabled')
    result.pack(side='left', fill='both', expand=True)
    scrollbar = ttk.Scrollbar(result_area, command=result.yview)
    scrollbar.pack(side='right', fill='y')
    result.configure(yscrollcommand=scrollbar.set)
    status = ttk.Label(frame, text='请选择题面或压缩包')
    status.grid(row=8, column=0, columnspan=2, sticky='w', pady=(12, 0))
    finished = queue.Queue()

    def show(text):
        result.configure(state='normal')
        result.delete('1.0', 'end')
        result.insert('1.0', text)
        result.configure(state='disabled')

    def poll():
        try:
            ok, text = finished.get_nowait()
        except queue.Empty:
            root.after(100, poll)
            return
        show(text)
        status.configure(text='检查完成' if ok else '请查看错误位置')
        button.configure(state='normal')

    def start():
        filename, companion, python = (value.get().strip() for value in paths)
        mode, kind = IMPORT_OPTIONS[import_option.get()]
        button.configure(state='disabled')
        status.configure(text='正在检查…')
        show('正在解析题目和数据。如有测试点，将运行标程。')

        def work():
            try:
                finished.put(check_files(filename, companion, mode=mode, kind=kind, python=python))
            except Exception as exc:
                finished.put((False, f'检查过程中发生错误\n{exc}'))

        threading.Thread(target=work, daemon=True).start()
        root.after(100, poll)

    button = ttk.Button(frame, text='开始检查', command=start)
    button.grid(row=8, column=2, sticky='e', pady=(12, 0))
    root.mainloop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', nargs='?', help='Markdown 题面或 ZIP/RAR 题目包，省略时打开窗口')
    parser.add_argument('data', nargs='?', default='', help='分开上传时与 Markdown 配套的 ZIP/RAR 数据包')
    parser.add_argument('--mode', choices=('single', 'batch'), help='按单题或批量上传规则检查')
    parser.add_argument('--kind', choices=tuple(KIND_LABELS), help='校验所选单题题型')
    parser.add_argument('--python', help='评测 Python 解释器完整路径')
    args = parser.parse_args()
    if not args.file:
        open_checker()
        return 0
    ok, report = check_files(args.file, args.data, mode=args.mode, kind=args.kind, python=args.python)
    print(report)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
