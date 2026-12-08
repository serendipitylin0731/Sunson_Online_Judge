# -*- coding: utf-8 -*-
"""题目分值和评测结果的整数表示。"""
import json
import re
from decimal import Decimal


MAX_SQLITE_INTEGER = 2**63 - 1
MAX_JS_INTEGER = 2**53 - 1


def parse_points(value):
    if type(value) is int and value >= 0:
        return value
    if isinstance(value, str) and re.fullmatch(r'[0-9]+', value):
        try:
            return int(value)
        except ValueError:
            return int(Decimal(value))
    raise ValueError('分值须为非负整数')


def points_text(value):
    try:
        return str(value)
    except ValueError:
        return format(Decimal(value), 'f')


def wire_points(value):
    """保留浏览器可以精确读取的 JSON 数字，更大的分值使用十进制文本。"""
    return value if value <= MAX_JS_INTEGER else points_text(value)


def sheet_points(value):
    """Excel 的数值单元格只保留 15 位有效数字。"""
    return value if value < 10**15 else points_text(value)


def default_case_points(count):
    if not count:
        return []
    base, remainder = divmod(100, count)
    return [base + 1] * remainder + [base] * (count - remainder)


def resolve_case_points(stored, count):
    weights = json.loads(stored) if isinstance(stored, str) else stored
    if weights is None or weights == []:
        return default_case_points(count)
    if not isinstance(weights, list) or len(weights) != count:
        raise ValueError('分值数量须与计分项数量一致')
    return [parse_points(value) for value in weights]


def submission_points(row):
    try:
        exact = row['score_exact']
    except (KeyError, IndexError):
        exact = ''
    return parse_points(exact or row['score'])


def split_points(value):
    """旧 score 列继续保存常规整数，超出 SQLite 整数范围时另存精确值。"""
    return (value, '') if value <= MAX_SQLITE_INTEGER else (0, points_text(value))
