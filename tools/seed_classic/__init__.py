# -*- coding: utf-8 -*-
"""把五批经典题汇总成一个列表。"""
from . import a_basic, b_popular, c_mid, d_high, e_advanced

ALL = (a_basic.PROBLEMS + b_popular.PROBLEMS + c_mid.PROBLEMS
       + d_high.PROBLEMS + e_advanced.PROBLEMS)

BATCHES = [
    ('入门', a_basic.PROBLEMS),
    ('普及-', b_popular.PROBLEMS),
    ('普及/提高-', c_mid.PROBLEMS),
    ('普及+/提高', d_high.PROBLEMS),
    ('提高+/省选- 与 省选/NOI-', e_advanced.PROBLEMS),
]
