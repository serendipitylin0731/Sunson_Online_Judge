# -*- coding: utf-8 -*-
"""经典题包的题目定义结构。

每道题由四部分组成：
  * 题面元信息（标题 / 难度 / 标签 / 参考出处 / 题面 / 输入输出格式 / 提示 / 样例）
  * gen(rnd) -> list[str]   生成 5 组测试输入（样例之外）
  * solve(inp) -> str       标准解法，用来自动算出每个测试点的期望输出
  * brute(inp) -> str       可选，朴素解法，用来和 solve 对拍

题面全部为本平台自写，不直接复制任何 OJ 的原文；source 字段只标注灵感来源，
方便学生按「采药」「导弹拦截」这类经典名字继续检索。
"""


def read_ints(text):
    return [int(x) for x in text.split()]


def read_lines(text):
    return [ln for ln in text.replace('\r\n', '\n').split('\n')]


class P:
    __slots__ = ('title', 'diff', 'tags', 'src', 'desc', 'inp', 'out', 'hint',
                 'sample', 'gen', 'solve', 'brute', 'tl', 'ml')

    def __init__(self, title, diff, tags, src, desc, inp, out, hint,
                 sample, gen, solve, brute=None, tl=2000, ml=256):
        self.title = title
        self.diff = diff
        self.tags = tags
        self.src = src
        self.desc = desc.strip()
        self.inp = inp.strip()
        self.out = out.strip()
        self.hint = (hint or '').strip()
        self.sample = sample          # (sample_in, sample_out)
        self.gen = gen
        self.solve = solve
        self.brute = brute
        self.tl = tl
        self.ml = ml

    def cases(self, rnd):
        """样例 + gen 生成的 5 组，共 6 个测试点。"""
        got = [self.sample[0]] + list(self.gen(rnd))
        if len(got) != 6:
            raise ValueError('%s 生成了 %d 组数据（应为 6）' % (self.title, len(got)))
        return got

    def tag_str(self):
        return '、'.join(self.tags)


def problem(bucket, **kw):
    bucket.append(P(**kw))
