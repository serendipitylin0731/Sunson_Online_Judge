# -*- coding: utf-8 -*-
"""编程题模板的拆分、校验与提交组装。"""
import ast
import hashlib
import re
import textwrap

MAX_CODE = 256 * 1024
BLANK = '{{填空}}'
BLOCK_MARKER = re.compile(r'([ \t]*)# (>>>|<<<) 自由编辑[ \t]*\n?\Z')


class TemplateError(ValueError):
    pass


def _newlines(text):
    return text.replace('\r\n', '\n').replace('\r', '\n')


def _split(source):
    fixed, regions, parts = [], [], []
    indent = None

    def flush_fixed():
        if fixed:
            parts.append({'kind': 'locked', 'text': ''.join(fixed)})
            fixed.clear()

    for line in source.splitlines(keepends=True):
        marker = BLOCK_MARKER.fullmatch(line)
        if marker:
            if marker[2] == '>>>':
                if indent is not None:
                    raise TemplateError('自由编辑区不能嵌套')
                flush_fixed()
                indent = marker[1]
            else:
                if indent is None or indent != marker[1]:
                    raise TemplateError('自由编辑区的开始、结束标记必须配对且缩进相同')
                parts.append({'kind': 'block', 'text': ''.join(regions), 'indent': indent})
                indent = None
                regions.clear()
        elif indent is not None:
            if BLANK in line:
                raise TemplateError('自由编辑区内无需再添加填空标记')
            if line.strip() and not line.startswith(indent):
                raise TemplateError('自由编辑区中的起始代码须保留所在代码块的缩进')
            regions.append(line[len(indent):] if line.startswith(indent) else '\n')
        else:
            lines = line.split(BLANK)
            for index, text in enumerate(lines):
                if index:
                    flush_fixed()
                    parts.append({'kind': 'blank'})
                if text:
                    fixed.append(text)
    if indent is not None:
        raise TemplateError('自由编辑区缺少结束标记')
    flush_fixed()
    return parts


def validate(source):
    if not isinstance(source, str) or len(source) > MAX_CODE:
        raise TemplateError('代码模板须为文本，且长度不能超过 256KB')
    source = _newlines(source)
    if not source.strip():
        return ''
    parts = _split(source)
    expected, skeleton = {}, []
    for i, part in enumerate(parts):
        kind = part['kind']
        if kind == 'locked':
            skeleton.append(part['text'])
            continue
        symbol = '__oj_region_%d__' % i
        while symbol in source:
            symbol += '_'
        expected[symbol] = kind
        if kind == 'block':
            if part['text'].strip():
                _fragment(part['text'], 'block', '自由编辑区的起始代码', allow_comments=True)
            skeleton.append(part['indent'] + symbol + '\n')
        else:
            skeleton.append('(' + symbol + ')')
    if not expected:
        raise TemplateError('请至少标记一个填空或自由编辑区')
    try:
        tree = ast.parse(''.join(skeleton), 'main.py')
        compile(tree, 'main.py', 'exec')
    except (SyntaxError, ValueError, RecursionError) as exc:
        raise TemplateError('代码模板无法编译：%s' % getattr(exc, 'msg', str(exc))) from None
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)}
    statements = {node.value.id for node in ast.walk(tree)
                  if isinstance(node, ast.Expr) and isinstance(node.value, ast.Name)}
    if any(symbol not in (statements if kind == 'block' else names) for symbol, kind in expected.items()):
        raise TemplateError('填空须位于 Python 表达式中，自由编辑区须占据独立的语句位置')
    return source


def version(source, score_mode='tests'):
    text = source if score_mode == 'tests' else score_mode + '\0' + source
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def editor(source, score_mode='tests'):
    return {'version': version(source, score_mode), 'parts': _split(source)}


def blank_count(source):
    parts = _split(source)
    if any(part['kind'] == 'block' for part in parts):
        raise TemplateError('按空计分只支持单行填空。包含自由编辑区的题目请选择测试点计分')
    return sum(part['kind'] == 'blank' for part in parts)


def _fragment(text, kind, label, allow_comments=False):
    if not isinstance(text, str) or not text.strip():
        raise TemplateError('%s不能为空' % label)
    text = _newlines(text)
    if '\f' in text:
        raise TemplateError('%s包含无效的缩进字符' % label)
    if kind == 'blank' and '\n' in text:
        raise TemplateError('%s只能填写单行 Python 表达式' % label)
    try:
        if kind == 'blank':
            expression = '(' + text.strip() + ')'
            ast.parse(expression, 'main.py', mode='eval')
            return expression
        tree = ast.parse(text, 'main.py')
    except (SyntaxError, ValueError, RecursionError) as exc:
        raise TemplateError('%s格式有误：%s' % (label, getattr(exc, 'msg', str(exc)))) from None
    if not tree.body and not allow_comments:
        raise TemplateError('%s需要填写 Python 语句' % label)
    return text.rstrip('\n')


def assemble(source, answers, *, literal=False):
    parts = _split(source)
    count = sum(part['kind'] != 'locked' for part in parts)
    if not isinstance(answers, list) or len(answers) != count:
        raise TemplateError('请在编辑器中填写全部可编辑区域后提交')
    if any(not isinstance(answer, str) for answer in answers):
        raise TemplateError('填空和自由编辑区须提交文本')
    if sum(map(len, answers)) > MAX_CODE:
        raise TemplateError('代码过长（上限 256KB）')
    pieces = []
    index = 0
    for part in parts:
        kind = part['kind']
        if kind == 'locked':
            pieces.append(part['text'])
            continue
        label = '第 %d 处%s' % (index + 1, '填空' if kind == 'blank' else '自由编辑区')
        if literal:
            value = _newlines(answers[index]).strip()
            if kind != 'blank' or not value or '\n' in value or '\0' in value:
                raise TemplateError('%s须填写单行文本' % label)
        else:
            value = _fragment(answers[index], kind, label)
        index += 1
        pieces.append(textwrap.indent(value, part['indent']) + '\n' if kind == 'block' else value)
    return ''.join(pieces)
