"""将本地文件检查结果整理为逐题诊断。"""
import json
from dataclasses import asdict, dataclass
from pathlib import Path

from . import problem_format

IMPORT_OPTIONS = {
    '自动识别': (None, None),
    '单题 · 普通编程题': ('single', 'standard'),
    '单题 · 代码填空（测试点计分）': ('single', 'fill_tests'),
    '单题 · 代码填空（按空计分）': ('single', 'fill_blanks'),
    '批量题目包': ('batch', None),
}
STATUS_LABELS = {'pass': '通过', 'draft': '待补数据', 'error': '未通过', 'note': '提醒'}


@dataclass
class Finding:
    title: str
    status: str
    reason: str


@dataclass
class Report:
    findings: list

    @property
    def counts(self):
        return {status: sum(row.status == status for row in self.findings) for status in STATUS_LABELS}

    def as_text(self):
        counts = self.counts
        summary = '   '.join(f'{STATUS_LABELS[status]} {count}' for status, count in counts.items())
        return summary + '\n\n' + '\n\n'.join(
            f'[{STATUS_LABELS[row.status]}] {row.title}\n{row.reason}' for row in self.findings)

    def as_json(self):
        return json.dumps({'counts': self.counts, 'findings': [asdict(row) for row in self.findings]},
                          ensure_ascii=False, indent=2)


def _read_file(name, *, companion=False):
    path = Path(name).expanduser()
    suffix = path.suffix.lower()
    if suffix == '.md' and not companion:
        limit = problem_format.MAX_MARKDOWN_BYTES
    elif suffix in problem_format.ARCHIVE_SUFFIXES:
        limit = problem_format.MAX_ARCHIVE_BYTES
    else:
        raise problem_format.ImportProblem('配套数据请选择 ZIP/RAR 包' if companion else '题目文件请选择 .md、.zip 或 .rar')
    try:
        with path.open('rb') as stream:
            data = stream.read(limit + 1)
    except FileNotFoundError:
        raise problem_format.ImportProblem(f'找不到文件「{path.name}」，请重新选择') from None
    if not 0 < len(data) <= limit:
        raise problem_format.ImportProblem(f'文件「{path.name}」须有内容且大小不超过 {limit // (1024 * 1024)} MB')
    return path.name, data


def inspect_files(primary, companion='', *, mode=None, kind=None, python=None, progress=None):
    filename = Path(primary).name if primary else '题目文件'
    try:
        if not primary:
            raise problem_format.ImportProblem('请先选择 Markdown 题面或题目压缩包')
        if python:
            python_file = Path(python).expanduser().resolve()
            if not python_file.is_file():
                raise problem_format.ImportProblem('找不到指定的 Python 解释器')
            python = str(python_file)
        filename, content = _read_file(primary)
        data = _read_file(companion, companion=True) if companion else None
        if kind and mode is None:
            mode = 'single'
        accepted, issues, _ = problem_format.prepare_problems(
            filename, content, companion=data, mode=mode, expected_kind=kind, python=python, progress=progress)
    except (OSError, problem_format.ImportProblem) as exc:
        return Report([Finding(filename, 'error', str(exc))])

    rows = []
    for index, problem, cases in accepted:
        title = problem['title']
        if problem['score_mode'] == 'blanks':
            count = len(json.loads(problem['blank_keys']))
            row = Finding(title, 'pass', f'代码模板与 {count} 个编号答案文件匹配。')
        elif cases:
            check = problem['reference_check']
            row = Finding(title, 'pass',
                          f'标程 main.py 已 AC，通过 {check["samples"]} 组题面样例和 {check["test_points"]} 个测试点。\n'
                          f'题目限时 {problem["time_limit"]} ms，内存上限 {problem["memory_limit"]} MB。')
        else:
            row = Finding(title, 'draft', '题面格式符合上传标准。补齐含 main.py 和成对 .in/.out 的测试数据包后才能开始评测。')
        rows.append((index, row))
    for issue in issues:
        index = issue['row'] if isinstance(issue['row'], int) else float('inf')
        row = Finding(issue['title'], 'error' if issue['kind'] == 'error' else 'note', issue['reason'])
        rows.append((index, row))
    rows.sort(key=lambda item: item[0])
    return Report([row for _, row in rows])
