# -*- coding: utf-8 -*-
"""把 100 道经典题灌进题库。

用法（在项目根目录下执行）：

    D:\\05_envs\\anaconda3\\python.exe tools\\seed_classic_problems.py            # 只校验，不写库
    D:\\05_envs\\anaconda3\\python.exe tools\\seed_classic_problems.py --write     # 校验通过后写库
    D:\\05_envs\\anaconda3\\python.exe tools\\seed_classic_problems.py --write --verify   # 写库并跑一遍端到端评测

设计要点：
1. 每道题只写「标程」和「数据生成器」，期望输出由标程现算，避免手抄答案出错；
2. 有 `brute` 的题目会额外用朴素解对拍，两边不一致立即报错，不写库；
3. 写库按标题查重，已存在的题默认跳过，不会覆盖你后来改过的题面；
4. 整个过程只 INSERT，不 DELETE、不 UPDATE 现有数据。
"""
import argparse
import inspect
import os
import random
import sys
import time
import traceback

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE not in sys.path:
    sys.path.insert(0, BASE)

from oj import db                           # noqa: E402
from tools.seed_classic import ALL, BATCHES  # noqa: E402

MAX_IN = 4 * 1024 * 1024
MAX_OUT = 4 * 1024 * 1024


# ------------------------------------------------------------------ 生成
def build_cases(p, seed):
    rnd = random.Random(seed)
    raw = p.cases(rnd)
    cases = []
    for k, inp in enumerate(raw):
        if not isinstance(inp, str):
            raise TypeError('第 %d 组输入不是字符串' % (k + 1))
        if inp and not inp.endswith('\n'):
            inp += '\n'
        out = p.solve(inp)
        if out is None:
            out = ''
        if not isinstance(out, str):
            out = str(out)
        if out and not out.endswith('\n'):
            out += '\n'
        if len(inp.encode('utf-8')) > MAX_IN:
            raise ValueError('第 %d 组输入超过 4MB' % (k + 1))
        if len(out.encode('utf-8')) > MAX_OUT:
            raise ValueError('第 %d 组输出超过 4MB' % (k + 1))
        cases.append({'input': inp, 'output': out})
    return cases


def check_problem(p, cases):
    """对拍 + 基本合法性检查，返回 (ok, messages)。"""
    msgs = []
    ok = True

    if not p.title or len(p.title) > 80:
        msgs.append('标题为空或超过 80 字')
        ok = False
    if p.diff not in db.DIFFICULTIES:
        msgs.append('难度「%s」不合法' % p.diff)
        ok = False
    if not p.tags:
        msgs.append('没有标签')
        ok = False
    for t in p.tags:
        if t not in db.ALL_TAGS:
            msgs.append('标签「%s」不在平台预设的 %d 个标签里' % (t, len(db.ALL_TAGS)))
            ok = False
    if len(p.src) > 40:
        msgs.append('来源超过 40 字')
        ok = False
    if len(cases) != 6:
        msgs.append('测试点不是 6 个')
        ok = False

    if p.brute is not None:
        for i, c in enumerate(cases):
            try:
                b = p.brute(c['input'])
            except Exception as e:
                msgs.append('第 %d 组暴力解异常：%s' % (i + 1, e))
                ok = False
                continue
            if b is None:
                continue
            b = str(b)
            if b and not b.endswith('\n'):
                b += '\n'
            if _norm(b) != _norm(c['output']):
                msgs.append('第 %d 组对拍不一致：标程 %r / 暴力 %r'
                            % (i + 1, _clip(c['output']), _clip(b)))
                ok = False
    return ok, msgs


def _norm(s):
    lines = [ln.rstrip(' \t') for ln in s.replace('\r\n', '\n').split('\n')]
    while lines and lines[-1] == '':
        lines.pop()
    return '\n'.join(lines)


def _clip(s, n=80):
    s = s.replace('\n', '\\n')
    return s if len(s) <= n else s[:n] + '…'


# ------------------------------------------------------------------ 写库
def write_db(problems, cases_map):
    admin = None
    created = skipped = 0
    rows = 0
    with db.get_conn() as conn:
        row = conn.execute("SELECT id FROM users WHERE role='admin' ORDER BY id LIMIT 1").fetchone()
        admin = row['id'] if row else 1
        for p in problems:
            hit = conn.execute('SELECT id FROM problems WHERE title=?', (p.title,)).fetchone()
            if hit:
                skipped += 1
                print('  跳过（同名已存在）：%s' % p.title)
                continue
            cur = conn.execute(
                'INSERT INTO problems(title,difficulty,tags,description,input_desc,output_desc,samples,'
                'hint,source,time_limit,memory_limit,visible,contest_only,created_by,created_at) '
                'VALUES(?,?,?,?,?,?,?,?,?,?,?,1,0,?,?)',
                (p.title, p.diff, json_dumps(p.tags), p.desc, p.inp, p.out,
                 json_dumps([{'input': p.sample[0], 'output': p.sample[1]}]),
                 p.hint, p.src[:40], p.tl, p.ml, admin, db.now_str()))
            pid = cur.lastrowid
            db.register_problem_tags(conn, p.tags)
            for i, c in enumerate(cases_map[p.title]):
                conn.execute('INSERT INTO testcases(problem_id,input,output,ordinal) VALUES(?,?,?,?)',
                             (pid, c['input'], c['output'], i))
                rows += 1
            created += 1
    return created, skipped, rows


def json_dumps(obj):
    import json
    return json.dumps(obj, ensure_ascii=False)


# ------------------------------------------------------------------ 端到端评测
CODE_HEAD = '''# -*- coding: utf-8 -*-
import sys, math, heapq, bisect
from collections import deque
from functools import lru_cache

'''

CODE_TAIL = '''

SOLVE = %s

if __name__ == "__main__":
    sys.stdout.write(SOLVE(sys.stdin.read()))
'''


def wrap_solution(p):
    src = inspect.getsource(p.solve)
    return CODE_HEAD + src + CODE_TAIL % p.solve.__name__


def _judge_worker(args):
    from oj import judge
    idx, title, code, cases, tl = args
    try:
        status, score, used, detail, msg = judge.judge(code, cases, tl)
        return idx, title, status, score, used, msg, [d['status'] for d in detail]
    except Exception:
        return idx, title, 'SE', 0, 0, traceback.format_exc()[-400:], []


def verify(problems, cases_map, jobs=4):
    import multiprocessing as mp
    tasks = [(i, p.title, wrap_solution(p), cases_map[p.title], p.tl)
             for i, p in enumerate(problems)]
    t0 = time.time()
    results = []
    with mp.Pool(jobs) as pool:
        for r in pool.imap_unordered(_judge_worker, tasks):
            results.append(r)
            print('  [%3d/%3d] %-28s %s' % (len(results), len(tasks), r[1], r[2]))
    results.sort()
    bad = [r for r in results if r[2] != 'AC']
    print('\n端到端评测：%d 题，AC %d，非 AC %d，耗时 %.1fs'
          % (len(results), len(results) - len(bad), len(bad), time.time() - t0))
    for r in bad:
        print('  ✗ %s → %s %s' % (r[1], r[2], r[5]))
    return not bad


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true', help='校验通过后写入数据库')
    ap.add_argument('--verify', action='store_true', help='写库后跑端到端评测（较慢）')
    ap.add_argument('--only', default='', help='只处理标题包含该关键词的题')
    ap.add_argument('--jobs', type=int, default=4, help='端到端评测的并行进程数')
    args = ap.parse_args()

    problems = list(ALL)
    for p in problems:
        p.diff = db.normalize_difficulty(p.diff)
    if args.only:
        problems = [p for p in problems if args.only in p.title]
    print('待处理题目：%d 道' % len(problems))

    # 1. 生成数据 + 对拍
    cases_map = {}
    failed = []
    t0 = time.time()
    for i, p in enumerate(problems):
        seed = 20261126 + i
        try:
            cases = build_cases(p, seed)
            ok, msgs = check_problem(p, cases)
            cases_map[p.title] = cases
            mark = 'ok' if ok else 'FAIL'
            print('  [%3d] %-30s %-12s %s' % (i + 1, p.title, p.diff, mark))
            if not ok:
                failed.append((p, msgs))
                for m in msgs:
                    print('        ! %s' % m)
        except Exception:
            failed.append((p, [traceback.format_exc()]))
            print('  [%3d] %-30s EXCEPTION' % (i + 1, p.title))
            traceback.print_exc()

    # 2. 汇总
    print('\n生成完毕，用时 %.1fs' % (time.time() - t0))
    dist = {}
    tags = {}
    for p in problems:
        dist[p.diff] = dist.get(p.diff, 0) + 1
        for t in p.tags:
            tags[t] = tags.get(t, 0) + 1
    print('难度分布：' + '，'.join('%s %d' % (d, dist.get(d, 0)) for d in db.DIFFICULTIES))
    print('标签覆盖：%d / %d' % (len(tags), len(db.ALL_TAGS)))
    missing = [t for t in db.ALL_TAGS if t not in tags]
    if missing:
        print('未用到的标签：' + '、'.join(missing))
    titles = [p.title for p in problems]
    dup = sorted({t for t in titles if titles.count(t) > 1})
    if dup:
        print('重复标题：' + '、'.join(dup))

    if failed:
        print('\n有 %d 道题未通过校验，已中止。' % len(failed))
        return 1

    if not args.write:
        print('\n（未加 --write，数据库没有改动）')
        if args.verify:
            verify(problems, cases_map, args.jobs)
        return 0

    # 3. 写库
    created, skipped, rows = write_db(problems, cases_map)
    print('\n写库完成：新增 %d 道，跳过 %d 道，写入测试点 %d 个' % (created, skipped, rows))

    if args.verify:
        verify(problems, cases_map, args.jobs)
    return 0


if __name__ == '__main__':
    sys.exit(main())
