# -*- coding: utf-8 -*-
"""星火 OJ — 学生代码查重（同题相似度）

思路（面向教学场景，不追求 MOSS 级别的抗混淆，但足够发现「改个变量名就交」）：

1. 用标准库 tokenize 把 Python 代码切成记号，丢掉注释、空行、缩进差异；
2. 变量名 / 函数名按首次出现顺序归一化成 v0、v1……，改名照样能认出骨架；
3. 数字统一成 N、字符串统一成 S，改常量、改提示语不影响结构比对；
4. 用 difflib.SequenceMatcher 算匹配记号占全部记号的比例，得到 0~1 的相似度。

这样既不会因为排版不同而漏判，也不会因为答案本身很短（比如 `print(a+b)`）
就把所有人都判成抄袭 —— 短代码的相似度天然偏高，前端会提示结合代码长度看。
"""
import io
import re
import difflib
import builtins
import keyword
import tokenize

_IGNORE = {
    tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT,
    tokenize.DEDENT, tokenize.ENCODING, tokenize.ENDMARKER,
}

# 关键字 + 内置名保留原样：它们是「骨架」的一部分，不能当成可随意改名的变量
_KEEP_NAMES = set(keyword.kwlist) | set(dir(builtins)) | {'match', 'case', '_'}


def _fallback_tokens(code):
    """tokenize 失败（语法不完整）时的兜底：按标识符/数字/符号粗切。"""
    tokens, names = [], {}
    for piece in re.findall(r'[A-Za-z_]\w*|\d+(?:\.\d+)?|==|!=|<=|>=|//|\*\*|\S', code):
        if piece[0].isalpha() or piece[0] == '_':
            if piece in _KEEP_NAMES:
                tokens.append(piece)
            else:
                tokens.append(names.setdefault(piece, 'v%d' % len(names)))
        elif piece[0].isdigit():
            tokens.append('N')
        else:
            tokens.append(piece)
    return tokens


def normalize(code):
    """把源码变成归一化的记号序列。"""
    code = (code or '').replace('\r\n', '\n').replace('\r', '\n')
    tokens, names = [], {}
    try:
        for tok in tokenize.generate_tokens(io.StringIO(code).readline):
            tt, s = tok.type, tok.string
            if tt in _IGNORE:
                continue
            if tt == tokenize.NAME:
                if s in _KEEP_NAMES:
                    tokens.append(s)
                else:
                    tokens.append(names.setdefault(s, 'v%d' % len(names)))
            elif tt == tokenize.NUMBER:
                tokens.append('N')
            elif tt == tokenize.STRING:
                tokens.append('S')
            elif tt == tokenize.OP:
                if s.strip():
                    tokens.append(s)
            else:
                if s.strip():
                    tokens.append(s)
    except (tokenize.TokenError, IndentationError, SyntaxError, ValueError):
        if not tokens:
            return _fallback_tokens(code)
    return tokens


def similarity(a, b, floor=0.0):
    """两个记号序列的相似度（0~1）。floor 用来提前丢弃明显不相似的组合。"""
    la, lb = len(a), len(b)
    if not la or not lb:
        return 0.0
    if la > lb:
        a, b, la, lb = b, a, lb, la
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    if floor > 0 and sm.real_quick_ratio() < floor:
        return 0.0
    return round(sm.ratio(), 4)


def signature(tokens):
    """完全一致（归一化后）的快速指纹，用于标出「一字不差」。"""
    import hashlib
    return hashlib.sha1(' '.join(tokens).encode('utf-8')).hexdigest()[:16]
