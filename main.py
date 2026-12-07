"""题目验收工具的 Windows 入口。"""
import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', nargs='?', help='题面或题目包')
    parser.add_argument('--data', default='', help='配套数据包')
    parser.add_argument('--mode', choices=('single', 'batch'), help='指定导入方式')
    parser.add_argument('--kind', choices=('standard', 'fill_tests', 'fill_blanks'), help='指定单题类型')
    parser.add_argument('--python', help='指定评测解释器路径')
    parser.add_argument('--report', type=Path, help='将检查结果写到所选的 JSON 文件')
    args = parser.parse_args()
    if args.report:
        from problem_inspector.inspect_files import inspect_files

        report = inspect_files(args.file, args.data, mode=args.mode, kind=args.kind, python=args.python)
        args.report.write_text(report.as_json() + '\n', encoding='utf-8')
        return 1 if report.counts['error'] else 0
    from problem_inspector.window import open_window

    open_window(args.file or '')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
