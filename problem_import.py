# -*- coding: utf-8 -*-
"""读取 Markdown 题面和压缩包测试数据。"""
import io
import os
import re
import shutil
import stat
import subprocess
import tempfile
import zipfile
from contextlib import ExitStack, contextmanager
from glob import escape as escape_glob
from pathlib import Path, PurePosixPath

try:
    import rarfile
except ImportError:
    rarfile = None

BSDTAR = shutil.which('bsdtar')
if os.name == 'nt':
    windows_tar = os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'System32', 'tar.exe')
    if os.path.isfile(windows_tar):
        BSDTAR = windows_tar
RAR_TAR = BSDTAR if not shutil.which('unrar') else None

MAX_MARKDOWN_BYTES = 1024 * 1024
MAX_ARCHIVE_BYTES = 32 * 1024 * 1024
MAX_TEST_FILE_BYTES = 8 * 1024 * 1024
MAX_TEST_BYTES = 64 * 1024 * 1024
MAX_TESTCASES = 2000
ARCHIVE_SUFFIXES = ('.zip', '.rar')
GRADING_SUFFIXES = {'.in', '.out', '.txt'}
TEXT_SECTIONS = {'题目描述': 'description', '输入格式': 'input_desc', '输出格式': 'output_desc',
                 '提示': 'hint', '代码模板': 'code_template'}
TEXT_FIELDS = {'difficulty', 'tags', 'source', 'score_mode'}
NUMBER_FIELDS = {'time_limit': (100, 20000), 'memory_limit': (16, 1024)}
BOOL_FIELDS = {'visible', 'contest_only'}
SAMPLE_HEADING = re.compile(r'样例(输入|输出) ([0-9]{1,3})')
FENCE = re.compile(r'^ {0,3}([`]{3,}|~{3,})(.*)$')


class ImportProblem(ValueError):
    pass


def _closing_fence(line, opening):
    match = FENCE.fullmatch(line)
    return (match and match[1][0] == opening[0] and len(match[1]) >= len(opening)
            and not match[2].strip())


def _fenced_text(lines, heading):
    lines = '\n'.join(lines).strip('\n').split('\n')
    opening = FENCE.fullmatch(lines[0])
    if (len(lines) < 2 or not opening or not _closing_fence(lines[-1], opening[1])
            or any(_closing_fence(line, opening[1]) for line in lines[1:-1])):
        raise ImportProblem('「%s」需要一个完整的代码块' % heading)
    return '\n'.join(lines[1:-1])


def _metadata(lines):
    values = {}
    for source in lines:
        line = source.strip()
        if not line or line.startswith('#'):
            continue
        key, colon, value = line.partition(':')
        key, value = key.strip(), value.strip()
        if not colon or key not in TEXT_FIELDS | NUMBER_FIELDS.keys() | BOOL_FIELDS:
            raise ImportProblem('未知题面字段「%s」' % key[:80])
        if key in values:
            raise ImportProblem('题面字段「%s」重复' % key)
        if key in NUMBER_FIELDS:
            low, high = NUMBER_FIELDS[key]
            if not re.fullmatch(r'[0-9]{1,5}', value) or not low <= int(value) <= high:
                raise ImportProblem('%s 必须是 %d 到 %d 的整数' % (key, low, high))
            value = int(value)
        elif key in BOOL_FIELDS:
            if value.lower() not in ('true', 'false'):
                raise ImportProblem('%s 必须填写 true 或 false' % key)
            value = value.lower() == 'true'
        elif key == 'tags':
            value = [tag for tag in re.split(r'[,，、;\s]+', value) if tag]
            if len(value) > 8:
                raise ImportProblem('标签最多 8 个')
        elif key == 'score_mode' and value not in ('tests', 'blanks'):
            raise ImportProblem('score_mode 须填写 tests（测试点计分）或 blanks（按空计分）')
        elif key == 'source' and len(value) > 40:
            raise ImportProblem('来源最多 40 个字符')
        values[key] = value
    return values


def markdown_problem(content, filename):
    if not content or len(content) > MAX_MARKDOWN_BYTES:
        raise ImportProblem('Markdown 文件必须有内容，且大小不超过 1 MB')
    try:
        text = content.decode('utf-8-sig').replace('\r\n', '\n').replace('\r', '\n')
    except UnicodeError:
        raise ImportProblem('请将 Markdown 文件保存为 UTF-8') from None
    title = PurePosixPath(filename.replace('\\', '/')).stem.strip()
    if not 1 <= len(title) <= 80:
        raise ImportProblem('文件名中的题目标题须为 1–80 个字符')
    lines = text.split('\n')
    values = {'title': title}
    if lines[0].strip() == '---':
        end = next((i for i in range(1, len(lines)) if lines[i].strip() == '---'), None)
        if end is None:
            raise ImportProblem('文件开头的题目设置缺少结束分隔线 ---')
        values.update(_metadata(lines[1:end]))
        lines = lines[end + 1:]

    sections = {}
    section = None
    opening = None
    for line in lines:
        heading = re.fullmatch(r'##[ \t]+(.+?)\s*', line) if opening is None else None
        if heading and (heading[1] in TEXT_SECTIONS or SAMPLE_HEADING.fullmatch(heading[1])):
            section = heading[1]
            if section in sections:
                raise ImportProblem('「%s」章节重复' % section)
            sections[section] = []
            continue
        if section is not None:
            sections[section].append(line)
        elif line.strip():
            raise ImportProblem('请按照模板填写「## 题目描述」等章节')
        if opening is not None:
            if _closing_fence(line, opening):
                opening = None
        else:
            match = FENCE.fullmatch(line)
            if match:
                opening = match[1]
    if opening is not None:
        raise ImportProblem('「%s」章节有未结束的代码块' % section)

    samples = {}
    for heading, body in sections.items():
        if heading in TEXT_SECTIONS:
            values[TEXT_SECTIONS[heading]] = (_fenced_text(body, heading) if heading == '代码模板'
                                              else '\n'.join(body).strip('\n'))
            continue
        field, number = SAMPLE_HEADING.fullmatch(heading).groups()
        number = int(number)
        if not 1 <= number <= 10:
            raise ImportProblem('样例编号必须介于 1 和 10 之间')
        parts = samples.setdefault(number, {})
        key = 'input' if field == '输入' else 'output'
        if key in parts:
            raise ImportProblem('「%s」章节重复' % heading)
        parts[key] = _fenced_text(body, heading)
    for number, sample in samples.items():
        if len(sample) != 2:
            raise ImportProblem('样例 %d 必须同时填写输入和输出' % number)
    values['samples'] = [samples[i] for i in sorted(samples)]
    return values


@contextmanager
def archive_files(content, suffix, wanted):
    if not content or len(content) > MAX_ARCHIVE_BYTES:
        raise ImportProblem('压缩包必须有内容，且大小不超过 32 MB')
    if suffix == '.rar' and rarfile is None:
        raise ImportProblem('RAR 导入需要在服务解释器中安装 rarfile')
    if suffix not in ARCHIVE_SUFFIXES:
        raise ImportProblem('请选择 .zip 或 .rar 压缩包')
    is_zip = suffix == '.zip'
    errors = (zipfile.BadZipFile, OSError, EOFError, RuntimeError, NotImplementedError)
    if rarfile is not None:
        errors += (rarfile.Error,)
    try:
        with ExitStack() as stack:
            source = io.BytesIO(content)
            if not is_zip and RAR_TAR:
                # bsdtar 读取原始压缩包并写到标准输出，不解包到文件系统。
                path = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='oj_rar_'))) / 'upload.rar'
                path.write_bytes(content)
                source = str(path)
            archive = stack.enter_context(
                zipfile.ZipFile(source) if is_zip else rarfile.RarFile(source, errors='strict'))
            if not is_zip and archive.needs_password():
                raise ImportProblem('请选择未加密的 RAR 压缩包')
            if not is_zip and len(archive.volumelist()) > 1:
                raise ImportProblem('请选择单卷 RAR 压缩包')
            files = {}
            for entry in archive.infolist():
                if entry.is_dir():
                    continue
                name = entry.filename.replace('\\', '/')
                parts = name.split('/')
                if (PurePosixPath(name).suffix.lower() not in wanted
                        or parts[0] == '__MACOSX' or parts[-1].startswith('._')):
                    continue
                if any(p in ('', '.', '..') for p in parts) or ':' in parts[0]:
                    raise ImportProblem('压缩包中存在无效的文件路径')
                if is_zip:
                    regular = stat.S_IFMT(entry.external_attr >> 16) in (0, stat.S_IFREG)
                else:
                    regular = entry.is_file() and not entry.file_redir
                if not regular:
                    raise ImportProblem('压缩包中只能导入普通文件')
                key = name.casefold()
                if key in files:
                    raise ImportProblem('压缩包内文件名重复「%s」' % name)
                files[key] = entry
            yield archive, files
    except errors as exc:
        if rarfile is not None and isinstance(exc, rarfile.RarCannotExec):
            raise ImportProblem('无法解压此 RAR。请使用 ZIP 或让服务端安装可用的 RAR 解压工具') from None
        raise ImportProblem('无法读取 %s 压缩包，请检查格式、完整性及解压工具' % suffix.upper()) from None


def read_entry(archive, entry, limit):
    if not 0 <= entry.file_size <= limit:
        raise ImportProblem('文件「%s」超过导入大小限制' % entry.filename)
    if RAR_TAR and rarfile is not None and isinstance(archive, rarfile.RarFile) and entry.compress_type != rarfile.RAR_M0:
        try:
            output = subprocess.run(
                [RAR_TAR, '-xOf', archive.filename, '--', escape_glob(entry.filename)],
                stdin=subprocess.DEVNULL, capture_output=True, check=True, timeout=15,
                creationflags=0x08000000 if os.name == 'nt' else 0)
        except (OSError, subprocess.SubprocessError):
            raise ImportProblem('无法解压 RAR 文件「%s」，请尝试 ZIP 或使用 UnRAR' % entry.filename) from None
        data = output.stdout
    else:
        with archive.open(entry) as stream:
            data = stream.read(entry.file_size + 1)
    if len(data) != entry.file_size:
        raise ImportProblem('文件「%s」的解压大小不一致' % entry.filename)
    return data


def _test_text(data, name):
    try:
        return data.decode('utf-8-sig')
    except UnicodeError:
        try:
            return data.decode('gb18030')
        except UnicodeError:
            raise ImportProblem('测试文件「%s」须使用 UTF-8 或 GB18030 文本编码' % name) from None


def _test_order(name):
    def number_key(part):
        significant = part.lstrip('0')
        return len(significant), significant

    parts = re.split(r'([0-9]+)', name)
    return [part if i % 2 == 0 else number_key(part) for i, part in enumerate(parts)]


def archive_grading_data(content, suffix, max_bytes=MAX_TEST_BYTES):
    with archive_files(content, suffix, GRADING_SUFFIXES) as (archive, entries):
        return read_grading_data(archive, entries, max_bytes)


def is_grading_entry(name):
    name = PurePosixPath(name)
    return name.suffix in ('.in', '.out') or (name.suffix == '.txt' and bool(re.fullmatch(r'[0-9]+', name.stem)))


def read_grading_data(archive, entries, max_bytes):
    files = {name: entry for name, entry in entries.items() if name.endswith(('.in', '.out'))}
    numbered = {}
    for name, entry in entries.items():
        stem = PurePosixPath(name).stem
        if name.endswith('.txt') and re.fullmatch(r'[0-9]+', stem):
            if len(stem) > 4 or not 1 <= int(stem) <= MAX_TESTCASES or int(stem) in numbered:
                raise ImportProblem('答案文件编号无效或重复「%s」' % entry.filename)
            numbered[int(stem)] = entry
    if numbered:
        if files:
            raise ImportProblem('同一题目请只放填空答案或测试点文件')
        size = sum(entry.file_size for entry in numbered.values())
        if size > max_bytes:
            raise ImportProblem('填空答案解压后超过本次导入的大小限制')
        if set(numbered) != set(range(1, len(numbered) + 1)):
            raise ImportProblem('答案文件须从 1.txt 起连续编号')
        keys = []
        for i in range(1, len(numbered) + 1):
            entry = numbered[i]
            text = _test_text(read_entry(archive, entry, MAX_TEST_FILE_BYTES), entry.filename)
            answers = list(dict.fromkeys(line.strip() for line in text.splitlines() if line.strip()))
            if not answers:
                raise ImportProblem('答案文件「%s」没有有效答案' % entry.filename)
            keys.append(answers)
        return {'score_mode': 'blanks', 'blank_keys': keys, 'testcases': []}, size
    pairs = {}
    for name, entry in files.items():
        stem, ext = name.rsplit('.', 1)
        pairs.setdefault(stem, {})[ext] = entry
    if not 1 <= len(pairs) <= MAX_TESTCASES:
        raise ImportProblem('压缩包须包含 1–%d 组 .in/.out 测试文件' % MAX_TESTCASES)
    for stem, pair in pairs.items():
        if len(pair) != 2:
            missing = 'out' if 'in' in pair else 'in'
            raise ImportProblem('测试点「%s」缺少 .%s 文件' % (stem, missing))
    size = sum(entry.file_size for entry in files.values())
    if size > max_bytes:
        raise ImportProblem('测试数据解压后超过本次导入的大小限制')
    cases = []
    for stem in sorted(pairs, key=_test_order):
        case = {}
        for ext, field in (('in', 'input'), ('out', 'output')):
            entry = pairs[stem][ext]
            case[field] = _test_text(read_entry(archive, entry, MAX_TEST_FILE_BYTES), entry.filename)
        cases.append(case)
    return {'score_mode': 'tests', 'testcases': cases}, size
