# -*- coding: utf-8 -*-
"""提高+/省选- 9 题与省选/NOI- 3 题：树状数组、线段树、ST 表、矩阵快速幂、
状压 DP、数位 DP、网络流、二分图匹配、倍增 LCA、Tarjan、单调队列优化 DP。"""
import sys
from collections import deque

from .spec import problem

PROBLEMS = []


# ------------------------------------------------------------------ 1
def gen_bit(rnd):
    out = []
    for _ in range(3):
        n, q = rnd.randint(1, 10), rnd.randint(1, 10)
        rows = ['%d %d' % (n, q), ' '.join(str(rnd.randint(-100, 100)) for _ in range(n))]
        for _ in range(q):
            if rnd.random() < 0.5:
                rows.append('1 %d %d' % (rnd.randint(1, n), rnd.randint(-50, 50)))
            else:
                l = rnd.randint(1, n)
                r = rnd.randint(l, n)
                rows.append('2 %d %d' % (l, r))
        out.append('\n'.join(rows))
    n, q = 100000, 100000
    rows = ['%d %d' % (n, q), ' '.join(str(rnd.randint(-1000, 1000)) for _ in range(n))]
    for _ in range(q):
        if rnd.random() < 0.5:
            rows.append('1 %d %d' % (rnd.randint(1, n), rnd.randint(-100, 100)))
        else:
            l = rnd.randint(1, n)
            r = rnd.randint(l, n)
            rows.append('2 %d %d' % (l, r))
    out.append('\n'.join(rows))
    out.append('5 5\n1 2 3 4 5\n2 1 3\n1 2 10\n2 1 3\n1 5 -5\n2 4 5')
    return out


def solve_bit(s):
    lines = s.strip().split('\n')
    n, q = map(int, lines[0].split())
    a = list(map(int, lines[1].split()))
    tree = [0] * (n + 2)

    def add(i, v):
        while i <= n:
            tree[i] += v
            i += i & -i

    def pref(i):
        r = 0
        while i > 0:
            r += tree[i]
            i -= i & -i
        return r

    for i, x in enumerate(a, 1):
        add(i, x)
    res = []
    for ln in lines[2:2 + q]:
        op = list(map(int, ln.split()))
        if op[0] == 1:
            add(op[1], op[2])
        else:
            res.append(str(pref(op[2]) - pref(op[1] - 1)))
    return '\n'.join(res)


def brute_bit(s):
    lines = s.strip().split('\n')
    n, q = map(int, lines[0].split())
    if n > 2000:                   # 暴力求和太慢，跳过对拍
        return None
    a = list(map(int, lines[1].split()))
    res = []
    for ln in lines[2:2 + q]:
        op = list(map(int, ln.split()))
        if op[0] == 1:
            a[op[1] - 1] += op[2]
        else:
            res.append(str(sum(a[op[1] - 1:op[2]])))
    return '\n'.join(res)


problem(PROBLEMS,
        title='树状数组：单点修改与区间查询',
        diff='提高+/省选-',
        tags=['树', '前缀和', '分治'],
        src='参考：洛谷 P3374 树状数组 1',
        desc='维护一个长度为 $n$ 的数组，支持两种操作：\n\n'
             '- `1 i v`：把 $a_i$ 加上 $v$；\n'
             '- `2 l r`：询问区间 $[l, r]$ 的和。\n\n'
             '操作数很多，暴力修改是 $O(1)$、查询是 $O(n)$，总复杂度太高。请用树状数组把两者都降到 $O(\\log n)$。',
        inp='第一行两个正整数 $n, q$（$1 \\le n, q \\le 2 \\times 10^5$）。\n\n'
            '第二行 $n$ 个整数（$|a_i| \\le 10^4$）。\n\n'
            '接下来 $q$ 行，每行是上面两种操作之一，保证 $1 \\le l \\le r \\le n$。',
        out='对每个查询操作输出一行，表示区间和。',
        hint='树状数组的第 $i$ 个位置管辖长度为 `lowbit(i)` 的区间；修改时 `i += i & -i` 向上跳，'
             '查询时 `i -= i & -i` 向下跳。',
        sample=('5 5\n1 2 3 4 5\n2 1 3\n1 2 10\n2 1 3\n1 5 -5\n2 4 5', '6\n16\n4'),
        gen=gen_bit,
        solve=solve_bit,
        brute=brute_bit)


# ------------------------------------------------------------------ 2
def gen_seg(rnd):
    out = []
    for _ in range(3):
        n, q = rnd.randint(1, 10), rnd.randint(1, 10)
        rows = ['%d %d' % (n, q), ' '.join(str(rnd.randint(0, 20)) for _ in range(n))]
        for _ in range(q):
            if rnd.random() < 0.55:
                l = rnd.randint(1, n)
                r = rnd.randint(l, n)
                rows.append('1 %d %d %d' % (l, r, rnd.randint(-5, 5)))
            else:
                l = rnd.randint(1, n)
                r = rnd.randint(l, n)
                rows.append('2 %d %d' % (l, r))
        out.append('\n'.join(rows))
    n, q = 30000, 30000
    rows = ['%d %d' % (n, q), ' '.join(str(rnd.randint(0, 1000)) for _ in range(n))]
    for _ in range(q):
        if rnd.random() < 0.55:
            l = rnd.randint(1, n)
            r = rnd.randint(l, n)
            rows.append('1 %d %d %d' % (l, r, rnd.randint(-100, 100)))
        else:
            l = rnd.randint(1, n)
            r = rnd.randint(l, n)
            rows.append('2 %d %d' % (l, r))
    out.append('\n'.join(rows))
    out.append('5 3\n1 2 3 4 5\n2 1 5\n1 2 4 10\n2 1 5')
    return out


def solve_seg(s):
    sys.setrecursionlimit(300000)
    lines = s.strip().split('\n')
    n, q = map(int, lines[0].split())
    a = list(map(int, lines[1].split()))
    size = 4 * n + 5
    sm = [0] * size
    lz = [0] * size

    def build(node, l, r):
        if l == r:
            sm[node] = a[l - 1]
            return
        mid = (l + r) // 2
        build(node * 2, l, mid)
        build(node * 2 + 1, mid + 1, r)
        sm[node] = sm[node * 2] + sm[node * 2 + 1]

    def push(node, l, r):
        if lz[node]:
            mid = (l + r) // 2
            for child, cl, cr in ((node * 2, l, mid), (node * 2 + 1, mid + 1, r)):
                sm[child] += lz[node] * (cr - cl + 1)
                lz[child] += lz[node]
            lz[node] = 0

    def update(node, l, r, ql, qr, v):
        if ql <= l and r <= qr:
            sm[node] += v * (r - l + 1)
            lz[node] += v
            return
        push(node, l, r)
        mid = (l + r) // 2
        if ql <= mid:
            update(node * 2, l, mid, ql, qr, v)
        if qr > mid:
            update(node * 2 + 1, mid + 1, r, ql, qr, v)
        sm[node] = sm[node * 2] + sm[node * 2 + 1]

    def query(node, l, r, ql, qr):
        if ql <= l and r <= qr:
            return sm[node]
        push(node, l, r)
        mid = (l + r) // 2
        res = 0
        if ql <= mid:
            res += query(node * 2, l, mid, ql, qr)
        if qr > mid:
            res += query(node * 2 + 1, mid + 1, r, ql, qr)
        return res

    build(1, 1, n)
    res = []
    for ln in lines[2:2 + q]:
        op = list(map(int, ln.split()))
        if op[0] == 1:
            update(1, 1, n, op[1], op[2], op[3])
        else:
            res.append(str(query(1, 1, n, op[1], op[2])))
    return '\n'.join(res)


def brute_seg(s):
    lines = s.strip().split('\n')
    n, q = map(int, lines[0].split())
    if n > 2000:                   # 暴力改区间太慢，跳过对拍
        return None
    a = list(map(int, lines[1].split()))
    res = []
    for ln in lines[2:2 + q]:
        op = list(map(int, ln.split()))
        if op[0] == 1:
            for i in range(op[1] - 1, op[2]):
                a[i] += op[3]
        else:
            res.append(str(sum(a[op[1] - 1:op[2]])))
    return '\n'.join(res)


problem(PROBLEMS,
        title='线段树：区间加与区间求和',
        diff='提高+/省选-',
        tags=['树', '分治', '前缀和'],
        src='参考：洛谷 P3372 线段树 1',
        desc='维护一个长度为 $n$ 的数组，支持两种操作：\n\n'
             '- `1 l r v`：把区间 $[l, r]$ 内的每个数都加上 $v$；\n'
             '- `2 l r`：询问区间 $[l, r]$ 的和。\n\n'
             '用差分只能做到「多次修改、最后一次查询」；本题修改和查询交错出现，需要线段树 + 懒标记。',
        inp='第一行两个正整数 $n, q$（$1 \\le n, q \\le 3 \\times 10^4$）。\n\n'
            '第二行 $n$ 个整数（$|a_i| \\le 10^4$）。\n\n'
            '接下来 $q$ 行，每行是上面两种操作之一。',
        out='对每个查询操作输出一行，表示区间和。',
        hint='每个结点维护区间和 `sum` 与懒标记 `add`。修改整段时只改 `sum` 和 `add`，'
             '下次访问子结点前再把标记下传（pushdown）。',
        sample=('5 3\n1 2 3 4 5\n2 1 5\n1 2 4 10\n2 1 5', '15\n45'),
        gen=gen_seg,
        solve=solve_seg,
        brute=brute_seg,
        tl=4000)


# ------------------------------------------------------------------ 3
def gen_st(rnd):
    out = []
    for _ in range(3):
        n, q = rnd.randint(1, 15), rnd.randint(1, 10)
        rows = ['%d %d' % (n, q), ' '.join(str(rnd.randint(-100, 100)) for _ in range(n))]
        for _ in range(q):
            l = rnd.randint(1, n)
            r = rnd.randint(l, n)
            rows.append('%d %d' % (l, r))
        out.append('\n'.join(rows))
    n, q = 100000, 100000
    rows = ['%d %d' % (n, q), ' '.join(str(rnd.randint(-10 ** 9, 10 ** 9)) for _ in range(n))]
    for _ in range(q):
        l = rnd.randint(1, n)
        r = rnd.randint(l, n)
        rows.append('%d %d' % (l, r))
    out.append('\n'.join(rows))
    out.append('5 3\n3 1 4 1 5\n1 5\n2 4\n1 2')
    return out


def solve_st(s):
    lines = s.strip().split('\n')
    n, q = map(int, lines[0].split())
    a = list(map(int, lines[1].split()))
    LOG = max(1, n.bit_length())
    table = [a]
    k = 1
    while (1 << k) <= n:
        prev = table[-1]
        half = 1 << (k - 1)
        cur = [max(prev[i], prev[i + half]) for i in range(n - (1 << k) + 1)]
        table.append(cur)
        k += 1
    res = []
    for ln in lines[2:2 + q]:
        l, r = map(int, ln.split())
        length = r - l + 1
        k = length.bit_length() - 1
        res.append(str(max(table[k][l - 1], table[k][r - (1 << k)])))
    return '\n'.join(res)


def brute_st(s):
    lines = s.strip().split('\n')
    n, q = map(int, lines[0].split())
    if n > 2000:                   # 每次询问扫一遍太慢，跳过对拍
        return None
    a = list(map(int, lines[1].split()))
    res = []
    for ln in lines[2:2 + q]:
        l, r = map(int, ln.split())
        res.append(str(max(a[l - 1:r])))
    return '\n'.join(res)


problem(PROBLEMS,
        title='ST 表：区间最大值',
        diff='提高+/省选-',
        tags=['分治', '动态规划', '思维'],
        src='参考：洛谷 P3865 ST 表',
        desc='给定一个长度为 $n$ 的数组，回答 $q$ 次询问：区间 $[l, r]$ 中的最大值是多少。\n\n'
             '数组不会修改，但询问很多。ST 表可以在 $O(n\\log n)$ 预处理后以 $O(1)$ 回答每次询问。',
        inp='第一行两个正整数 $n, q$（$1 \\le n, q \\le 10^5$）。\n\n'
            '第二行 $n$ 个整数（$|a_i| \\le 10^9$）。\n\n'
            '接下来 $q$ 行，每行两个正整数 $l, r$（$1 \\le l \\le r \\le n$）。',
        out='共 $q$ 行，每行一个整数，表示区间最大值。',
        hint='`st[k][i]` 表示从 $i$ 开始、长度为 $2^k$ 的区间最大值。'
             '查询长度 $len$ 时取 $k = \\lfloor \\log_2 len \\rfloor$，答案是两段重叠区间的较大值。',
        sample=('5 3\n3 1 4 1 5\n1 5\n2 4\n1 2', '5\n4\n3'),
        gen=gen_st,
        solve=solve_st,
        brute=brute_st)


# ------------------------------------------------------------------ 4
def gen_matpow(rnd):
    return [str(rnd.randint(1, 100)) for _ in range(3)] + ['1000000000000000000', '2']


def solve_matpow(s):
    n = int(s.strip())
    MOD = 1000000007

    def mul(a, b):
        return [[(a[0][0] * b[0][0] + a[0][1] * b[1][0]) % MOD,
                 (a[0][0] * b[0][1] + a[0][1] * b[1][1]) % MOD],
                [(a[1][0] * b[0][0] + a[1][1] * b[1][0]) % MOD,
                 (a[1][0] * b[0][1] + a[1][1] * b[1][1]) % MOD]]

    result = [[1, 0], [0, 1]]
    base = [[1, 1], [1, 0]]
    e = n - 1
    while e:
        if e & 1:
            result = mul(result, base)
        base = mul(base, base)
        e >>= 1
    return str(result[0][0] % MOD)


def brute_matpow(s):
    n = int(s.strip())
    if n > 100000:                 # 线性递推太慢，跳过对拍
        return None
    a, b = 1, 1
    for _ in range(n - 1):
        a, b = b, a + b
    return str(a % 1000000007)


problem(PROBLEMS,
        title='矩阵快速幂求斐波那契',
        diff='提高+/省选-',
        tags=['数学', '分治', '动态规划'],
        src='参考：洛谷 P1962 斐波那契数列',
        desc='斐波那契数列满足 $f(1)=f(2)=1$，$f(n)=f(n-1)+f(n-2)$。求 $f(n) \\bmod (10^9+7)$。\n\n'
             '$n$ 可能达到 $10^{18}$，递推 $n$ 次必然超时，需要用矩阵快速幂把复杂度降到 $O(\\log n)$。',
        inp='一个正整数 $n$（$1 \\le n \\le 10^{18}$）。',
        out='一个整数，表示 $f(n) \\bmod (10^9+7)$。',
        hint='$\\begin{bmatrix}1&1\\\\1&0\\end{bmatrix}^{n-1}$ 的左上角就是 $f(n)$。'
             '矩阵乘法满足结合律，可以像整数一样快速幂。',
        sample=('10', '55'),
        gen=gen_matpow,
        solve=solve_matpow,
        brute=brute_matpow)


# ------------------------------------------------------------------ 5
def gen_tsp(rnd):
    out = []
    for _ in range(4):
        n = rnd.randint(2, 7)
        rows = [str(n)]
        for i in range(n):
            rows.append(' '.join('0' if i == j else str(rnd.randint(1, 20)) for j in range(n)))
        out.append('\n'.join(rows))
    out.append('4\n0 1 9 1\n1 0 1 9\n9 1 0 1\n1 9 1 0')
    return out


def solve_tsp(s):
    lines = s.strip().split('\n')
    n = int(lines[0])
    d = [list(map(int, lines[1 + i].split())) for i in range(n)]
    INF = 10 ** 15
    full = 1 << n
    dp = [[INF] * n for _ in range(full)]
    dp[1][0] = 0
    for mask in range(full):
        if not (mask & 1):
            continue
        for u in range(n):
            if dp[mask][u] >= INF or not (mask >> u & 1):
                continue
            for v in range(1, n):
                if mask >> v & 1:
                    continue
                nm = mask | (1 << v)
                nd = dp[mask][u] + d[u][v]
                if nd < dp[nm][v]:
                    dp[nm][v] = nd
    best = min(dp[full - 1][u] + d[u][0] for u in range(1, n))
    return str(best)


def brute_tsp(s):
    import itertools
    lines = s.strip().split('\n')
    n = int(lines[0])
    d = [list(map(int, lines[1 + i].split())) for i in range(n)]
    best = 10 ** 15
    for perm in itertools.permutations(range(1, n)):
        cur, total = 0, 0
        for v in perm:
            total += d[cur][v]
            cur = v
        total += d[cur][0]
        best = min(best, total)
    return str(best)


problem(PROBLEMS,
        title='旅行商问题（状压 DP）',
        diff='提高+/省选-',
        tags=['动态规划', '图论', '枚举'],
        src='参考：洛谷 P1171 售货员的难题',
        desc='有 $n$ 个城市，编号 $0 \\sim n-1$，任意两个城市之间都有直达道路，距离由矩阵给出（对角线为 0）。\n\n'
             '从 0 号城市出发，经过每个城市**恰好一次**，最后回到 0 号城市，求最短总路程。',
        inp='第一行一个整数 $n$（$2 \\le n \\le 10$）。\n\n'
            '接下来 $n$ 行，每行 $n$ 个非负整数，表示距离矩阵。',
        out='一个整数，表示最短回路长度。',
        hint='用二进制数 $mask$ 表示已经访问过的城市集合，`dp[mask][u]` 表示当前在 $u$ 的最短路程。'
             '转移时枚举下一个未访问的城市，复杂度 $O(2^n n^2)$。',
        sample=('4\n0 1 9 1\n1 0 1 9\n9 1 0 1\n1 9 1 0', '4'),
        gen=gen_tsp,
        solve=solve_tsp,
        brute=brute_tsp)


# ------------------------------------------------------------------ 6
def gen_digit(rnd):
    return [str(rnd.randint(1, 10 ** 6)) for _ in range(3)] + ['1000000000000000000', '999']


def solve_digit(s):
    n = s.strip()
    from functools import lru_cache

    @lru_cache(None)
    def dfs(pos, tight):
        if pos == len(n):
            return 1
        limit = int(n[pos]) if tight else 9
        total = 0
        for d in range(limit + 1):
            if d == 4 or d == 7:
                continue
            total += dfs(pos + 1, tight and d == limit)
        return total
    # 统计 [0, n]，再扣掉 0
    return str(dfs(0, True) - 1)


def brute_digit(s):
    n = int(s.strip())
    if n > 200000:                 # 逐个枚举太慢，跳过对拍
        return None
    cnt = 0
    for x in range(1, n + 1):
        if '4' not in str(x) and '7' not in str(x):
            cnt += 1
    return str(cnt)


problem(PROBLEMS,
        title='不含 4 和 7 的数',
        diff='提高+/省选-',
        tags=['动态规划', '数学', '枚举'],
        src='参考：洛谷 P4124 手机号码（简化）',
        desc='统计 $1 \\sim n$ 中有多少个数，其十进制表示里既不含数字 4，也不含数字 7。\n\n'
             '$n$ 最大可达 $10^{18}$，逐个枚举是不可能的，请用数位 DP。',
        inp='一个正整数 $n$（$1 \\le n \\le 10^{18}$）。',
        out='一个整数，表示满足条件的数的个数。',
        hint='从高位到低位填数字，状态只需要「当前处理到第几位」和「是否贴着上界」。'
             '贴着上界时下一位最多填到 $n$ 的对应位，否则可以填 0~9。',
        sample=('20', '16'),
        gen=gen_digit,
        solve=solve_digit,
        brute=brute_digit)


# ------------------------------------------------------------------ 7
def gen_dinic(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(2, 8)
        m = rnd.randint(n - 1, 14)
        edges = []
        for i in range(1, n):
            edges.append((i, i + 1 if i + 1 <= n else n, rnd.randint(1, 10)))
        for _ in range(m - (n - 1)):
            a = rnd.randint(1, n)
            b = rnd.randint(1, n)
            if a != b:
                edges.append((a, b, rnd.randint(1, 10)))
        out.append('%d %d\n%s' % (n, len(edges), '\n'.join('%d %d %d' % e for e in edges)))
    n, m = 200, 1000
    edges = []
    for i in range(1, n):
        edges.append((i, i + 1, rnd.randint(1, 100)))
    for _ in range(m - (n - 1)):
        a = rnd.randint(1, n)
        b = rnd.randint(1, n)
        if a != b:
            edges.append((a, b, rnd.randint(1, 100)))
    out.append('%d %d\n%s' % (n, len(edges), '\n'.join('%d %d %d' % e for e in edges)))
    out.append('4 5\n1 2 3\n1 3 2\n2 3 1\n2 4 2\n3 4 3')
    return out


def solve_dinic(s):
    lines = s.strip().split('\n')
    n, m = map(int, lines[0].split())
    graph = [[] for _ in range(n + 1)]

    def add(u, v, c):
        graph[u].append([v, c, len(graph[v])])
        graph[v].append([u, 0, len(graph[u]) - 1])

    for ln in lines[1:1 + m]:
        u, v, c = map(int, ln.split())
        add(u, v, c)
    INF = 10 ** 18
    flow = 0
    while True:
        level = [-1] * (n + 1)
        level[1] = 0
        q = deque([1])
        while q:
            u = q.popleft()
            for v, c, _ in graph[u]:
                if c > 0 and level[v] < 0:
                    level[v] = level[u] + 1
                    q.append(v)
        if level[n] < 0:
            break
        it = [0] * (n + 1)

        def dfs(u, f):
            if u == n:
                return f
            while it[u] < len(graph[u]):
                e = graph[u][it[u]]
                v, c, rev = e
                if c > 0 and level[v] == level[u] + 1:
                    d = dfs(v, min(f, c))
                    if d > 0:
                        e[1] -= d
                        graph[v][rev][1] += d
                        return d
                it[u] += 1
            return 0

        while True:
            f = dfs(1, INF)
            if not f:
                break
            flow += f
    return str(flow)


problem(PROBLEMS,
        title='网络最大流（Dinic）',
        diff='提高+/省选-',
        tags=['图论', '搜索', '队列'],
        src='参考：洛谷 P3376 网络最大流',
        desc='给定一个有向带权图，每条边有一个容量。源点是 1，汇点是 $n$，求从源点到汇点的最大流量。\n\n'
             '流量必须满足：每条边的流量不超过容量；除源点汇点外，每个点流入等于流出。',
        inp='第一行两个正整数 $n, m$（$2 \\le n \\le 200$，$1 \\le m \\le 1000$）。\n\n'
            '接下来 $m$ 行，每行三个正整数 $u, v, c$（$1 \\le c \\le 10^4$），表示一条 $u \\to v$、容量为 $c$ 的边。',
        out='一个整数，表示最大流。',
        hint='Dinic：先 BFS 分层，再沿层数递增的路径 DFS 多路增广；当前弧优化可以避免重复检查已经满的边。',
        sample=('4 5\n1 2 3\n1 3 2\n2 3 1\n2 4 2\n3 4 3', '5'),
        gen=gen_dinic,
        solve=solve_dinic)


# ------------------------------------------------------------------ 8
def gen_match(rnd):
    out = []
    for _ in range(4):
        n, m = rnd.randint(1, 6), rnd.randint(1, 6)
        e = rnd.randint(1, min(12, n * m))
        rows = ['%d %d %d' % (n, m, e)]
        for _ in range(e):
            rows.append('%d %d' % (rnd.randint(1, n), rnd.randint(1, m)))
        out.append('\n'.join(rows))
    out.append('3 3 4\n1 1\n1 2\n2 2\n3 2')
    return out


def solve_match(s):
    lines = s.strip().split('\n')
    n, m, e = map(int, lines[0].split())
    adj = [[] for _ in range(n + 1)]
    for ln in lines[1:1 + e]:
        u, v = map(int, ln.split())
        adj[u].append(v)
    match = [0] * (m + 1)

    def dfs(u, seen):
        for v in adj[u]:
            if seen[v]:
                continue
            seen[v] = True
            if match[v] == 0 or dfs(match[v], seen):
                match[v] = u
                return True
        return False

    cnt = 0
    for u in range(1, n + 1):
        if dfs(u, [False] * (m + 1)):
            cnt += 1
    return str(cnt)


problem(PROBLEMS,
        title='二分图最大匹配',
        diff='提高+/省选-',
        tags=['图论', '递归', '搜索'],
        src='参考：洛谷 P3386 二分图最大匹配',
        desc='有 $n$ 个左部点和 $m$ 个右部点，给出若干条可以配对的边。'
             '每个点最多只能配对一次，求最多能配出多少对。',
        inp='第一行三个正整数 $n, m, e$（$1 \\le n, m \\le 500$，$1 \\le e \\le 5000$）。\n\n'
            '接下来 $e$ 行，每行两个正整数 $u, v$，表示左部点 $u$ 可以和右部点 $v$ 配对。',
        out='一个整数，表示最大匹配数。',
        hint='匈牙利算法：依次为每个左部点找增广路，如果冲突就让原来的点「让位」去尝试别的右部点。',
        sample=('3 3 4\n1 1\n1 2\n2 2\n3 2', '2'),
        gen=gen_match,
        solve=solve_match)


# ------------------------------------------------------------------ 9
def gen_lca(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(2, 12)
        rows = ['%d %d' % (n, 8)]
        for i in range(2, n + 1):
            rows.append('%d %d' % (rnd.randint(1, i - 1), i))
        for _ in range(8):
            rows.append('%d %d' % (rnd.randint(1, n), rnd.randint(1, n)))
        out.append('\n'.join(rows))
    n = 50000
    rows = ['%d %d' % (n, 50000)]
    for i in range(2, n + 1):
        rows.append('%d %d' % (rnd.randint(max(1, i - 10), i - 1), i))
    for _ in range(50000):
        rows.append('%d %d' % (rnd.randint(1, n), rnd.randint(1, n)))
    out.append('\n'.join(rows))
    out.append('5 3\n1 2\n1 3\n3 4\n3 5\n4 5\n2 4\n1 5')
    return out


def solve_lca(s):
    lines = s.strip().split('\n')
    n, q = map(int, lines[0].split())
    adj = [[] for _ in range(n + 1)]
    for ln in lines[1:n]:
        a, b = map(int, ln.split())
        adj[a].append(b)
        adj[b].append(a)
    LOG = max(1, n.bit_length())
    up = [[0] * (n + 1) for _ in range(LOG)]
    depth = [0] * (n + 1)
    seen = [False] * (n + 1)
    seen[1] = True
    q1 = deque([1])
    while q1:
        u = q1.popleft()
        for v in adj[u]:
            if not seen[v]:
                seen[v] = True
                depth[v] = depth[u] + 1
                up[0][v] = u
                q1.append(v)
    for k in range(1, LOG):
        pk, ck = up[k - 1], up[k]
        for v in range(1, n + 1):
            ck[v] = pk[pk[v]]
    res = []
    for ln in lines[n:n + q]:
        a, b = map(int, ln.split())
        if depth[a] < depth[b]:
            a, b = b, a
        diff = depth[a] - depth[b]
        k = 0
        while diff:
            if diff & 1:
                a = up[k][a]
            diff >>= 1
            k += 1
        if a != b:
            for k in range(LOG - 1, -1, -1):
                if up[k][a] != up[k][b]:
                    a = up[k][a]
                    b = up[k][b]
            a = up[0][a]
        res.append(str(a))
    return '\n'.join(res)


problem(PROBLEMS,
        title='最近公共祖先（倍增）',
        diff='提高+/省选-',
        tags=['树', '动态规划', '搜索'],
        src='参考：洛谷 P3379 最近公共祖先',
        desc='给定一棵以 1 为根的有根树，回答 $q$ 次询问：两个结点的最近公共祖先（LCA）是谁。',
        inp='第一行两个正整数 $n, q$（$1 \\le n, q \\le 10^5$）。\n\n'
            '接下来 $n-1$ 行，每行两个整数 $u, v$，表示一条边。\n\n'
            '接下来 $q$ 行，每行两个整数 $a, b$，表示一次询问。',
        out='共 $q$ 行，每行一个整数，表示 LCA 的编号。',
        hint='先 BFS 求出每个点的深度与 $2^0$ 级祖先，再递推 `up[k][v] = up[k-1][up[k-1][v]]`。'
             '询问时先把深的点跳到同一深度，再一起往上跳。',
        sample=('5 3\n1 2\n1 3\n3 4\n3 5\n4 5\n2 4\n1 5', '3\n1\n1'),
        gen=gen_lca,
        solve=solve_lca)


# ------------------------------------------------------------------ 10
def gen_scc(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(2, 8)
        m = rnd.randint(1, 14)
        rows = ['%d %d' % (n, m)]
        for _ in range(m):
            a = rnd.randint(1, n)
            b = rnd.randint(1, n)
            while b == a:
                b = rnd.randint(1, n)
            rows.append('%d %d' % (a, b))
        out.append('\n'.join(rows))
    n, m = 20000, 40000
    rows = ['%d %d' % (n, m)]
    for _ in range(m):
        a = rnd.randint(1, n)
        b = rnd.randint(1, n)
        while b == a:
            b = rnd.randint(1, n)
        rows.append('%d %d' % (a, b))
    out.append('\n'.join(rows))
    out.append('5 5\n1 2\n2 3\n3 1\n3 4\n4 5')
    return out


def solve_scc(s):
    # Python 递归 2 万层会爆栈，这里用 Kosaraju：两次迭代 DFS，结果和 Tarjan 一致
    lines = s.strip().split('\n')
    n, m = map(int, lines[0].split())
    adj = [[] for _ in range(n + 1)]
    radj = [[] for _ in range(n + 1)]
    for ln in lines[1:1 + m]:
        a, b = map(int, ln.split())
        adj[a].append(b)
        radj[b].append(a)

    seen = [False] * (n + 1)
    order = []
    for s0 in range(1, n + 1):
        if seen[s0]:
            continue
        seen[s0] = True
        stack = [(s0, 0)]
        while stack:
            u, idx = stack[-1]
            if idx < len(adj[u]):
                v = adj[u][idx]
                stack[-1] = (u, idx + 1)
                if not seen[v]:
                    seen[v] = True
                    stack.append((v, 0))
            else:
                order.append(u)
                stack.pop()

    comp = [0] * (n + 1)
    sizes = []
    cid = 0
    for s0 in reversed(order):
        if comp[s0]:
            continue
        cid += 1
        size = 0
        comp[s0] = cid
        stack = [s0]
        while stack:
            u = stack.pop()
            size += 1
            for v in radj[u]:
                if not comp[v]:
                    comp[v] = cid
                    stack.append(v)
        sizes.append(size)
    return '%d %d' % (len(sizes), max(sizes))


problem(PROBLEMS,
        title='强连通分量（Tarjan）',
        diff='省选/NOI-',
        tags=['图论', '搜索', '栈'],
        src='参考：洛谷 P2863 牛的舞会',
        desc='有向图中，如果两个点可以互相到达，它们就属于同一个**强连通分量**。\n\n'
             '给定一个有向图，求强连通分量的个数，以及最大的强连通分量包含多少个点。',
        inp='第一行两个正整数 $n, m$（$1 \\le n \\le 20000$，$1 \\le m \\le 40000$）。\n\n'
            '接下来 $m$ 行，每行两个整数 $u, v$，表示一条 $u \\to v$ 的有向边。',
        out='一行两个整数：强连通分量个数、最大分量的大小。',
        hint='Tarjan 算法维护 `dfn`（访问时间）和 `low`（能回溯到的最早时间），'
             '用栈保存当前路径上的点；当 `low[u] == dfn[u]` 时弹栈得到一个分量。\n\n'
             '也可以用 Kosaraju：先 DFS 求后序，再在反图上按逆后序 DFS，每次能染到的点就是一个分量。'
             'Python 里 $n$ 较大时递归会爆栈，建议写成迭代版。',
        sample=('5 5\n1 2\n2 3\n3 1\n3 4\n4 5', '3 3'),
        gen=gen_scc,
        solve=solve_scc)


# ------------------------------------------------------------------ 11
def gen_gss(rnd):
    out = []
    for _ in range(3):
        n, q = rnd.randint(1, 10), rnd.randint(1, 8)
        rows = ['%d %d' % (n, q), ' '.join(str(rnd.randint(-20, 20)) for _ in range(n))]
        for _ in range(q):
            if rnd.random() < 0.5:
                rows.append('1 %d %d' % (rnd.randint(1, n), rnd.randint(-10, 10)))
            else:
                rows.append('2')
        out.append('\n'.join(rows))
    n, q = 30000, 30000
    rows = ['%d %d' % (n, q), ' '.join(str(rnd.randint(-100, 100)) for _ in range(n))]
    for _ in range(q):
        if rnd.random() < 0.5:
            rows.append('1 %d %d' % (rnd.randint(1, n), rnd.randint(-50, 50)))
        else:
            rows.append('2')
    out.append('\n'.join(rows))
    out.append('5 3\n-1 2 -3 4 -5\n2\n1 3 10\n2')
    return out


def solve_gss(s):
    sys.setrecursionlimit(300000)
    lines = s.strip().split('\n')
    n, q = map(int, lines[0].split())
    a = list(map(int, lines[1].split()))
    size = 4 * n + 5
    sm = [0] * size
    lm = [0] * size
    rm = [0] * size
    mx = [0] * size

    def pull(o):
        lc, rc = o * 2, o * 2 + 1
        sm[o] = sm[lc] + sm[rc]
        lm[o] = max(lm[lc], sm[lc] + lm[rc])
        rm[o] = max(rm[rc], sm[rc] + rm[lc])
        mx[o] = max(mx[lc], mx[rc], rm[lc] + lm[rc])

    def build(o, l, r):
        if l == r:
            v = a[l - 1]
            sm[o] = lm[o] = rm[o] = mx[o] = v
            return
        mid = (l + r) // 2
        build(o * 2, l, mid)
        build(o * 2 + 1, mid + 1, r)
        pull(o)

    def update(o, l, r, pos, v):
        if l == r:
            sm[o] = lm[o] = rm[o] = mx[o] = v
            return
        mid = (l + r) // 2
        if pos <= mid:
            update(o * 2, l, mid, pos, v)
        else:
            update(o * 2 + 1, mid + 1, r, pos, v)
        pull(o)

    build(1, 1, n)
    res = []
    for ln in lines[2:2 + q]:
        op = list(map(int, ln.split()))
        if op[0] == 1:
            update(1, 1, n, op[1], op[2])
        else:
            res.append(str(mx[1]))
    return '\n'.join(res)


def brute_gss(s):
    lines = s.strip().split('\n')
    n, q = map(int, lines[0].split())
    if n > 2000:                   # 每次询问重扫太慢，跳过对拍
        return None
    a = list(map(int, lines[1].split()))
    res = []
    for ln in lines[2:2 + q]:
        op = list(map(int, ln.split()))
        if op[0] == 1:
            a[op[1] - 1] = op[2]
        else:
            best = cur = a[0]
            for x in a[1:]:
                cur = max(x, cur + x)
                best = max(best, cur)
            res.append(str(best))
    return '\n'.join(res)


problem(PROBLEMS,
        title='线段树维护最大子段和',
        diff='省选/NOI-',
        tags=['树', '分治', '动态规划'],
        src='参考：SPOJ GSS3 / 洛谷 P4513 小白逛公园',
        desc='维护一个长度为 $n$ 的数组，支持两种操作：\n\n'
             '- `1 i v`：把 $a_i$ 改成 $v$；\n'
             '- `2`：询问当前数组的**最大子段和**（不能为空段）。\n\n'
             '带修改的最大子段和，需要线段树在每个结点维护四个值。',
        inp='第一行两个正整数 $n, q$（$1 \\le n, q \\le 3 \\times 10^4$）。\n\n'
            '第二行 $n$ 个整数（$|a_i| \\le 10^4$）。\n\n'
            '接下来 $q$ 行，每行一个操作，格式如上。',
        out='对每个查询操作输出一行，表示当前的最大子段和。',
        hint='每个结点维护：区间和 `sum`、必须含左端点的最大子段和 `lmax`、'
             '必须含右端点的 `rmax`、区间内最大子段和 `mx`。合并时 `mx = max(左mx, 右mx, 左rmax+右lmax)`。',
        sample=('5 3\n-1 2 -3 4 -5\n2\n1 3 10\n2', '4\n16'),
        gen=gen_gss,
        solve=solve_gss,
        brute=brute_gss,
        tl=4000)


# ------------------------------------------------------------------ 12
def gen_mqpack(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(1, 6)
        m = rnd.randint(1, 20)
        rows = ['%d %d' % (n, m)]
        for _ in range(n):
            rows.append('%d %d %d' % (rnd.randint(1, 6), rnd.randint(1, 12), rnd.randint(1, 5)))
        out.append('\n'.join(rows))
    n, m = 100, 10000
    rows = ['%d %d' % (n, m)]
    for _ in range(n):
        rows.append('%d %d %d' % (rnd.randint(1, 100), rnd.randint(1, 100), rnd.randint(1, 100)))
    out.append('\n'.join(rows))
    out.append('2 10\n5 10 1\n3 4 3')
    return out


def solve_mqpack(s):
    lines = s.strip().split('\n')
    n, m = map(int, lines[0].split())
    dp = [0] * (m + 1)
    NEG = -10 ** 18
    for ln in lines[1:1 + n]:
        w, v, c = map(int, ln.split())
        if w > m:
            continue
        new = dp[:]
        for r in range(w):
            # 单调队列维护 dp[j - k*w] - k*v 的最大值
            dq = deque()
            k = 0
            j = r
            while j <= m:
                val = dp[j] - k * v
                while dq and dq[-1][1] <= val:
                    dq.pop()
                dq.append((k, val))
                while dq[0][0] < k - c:
                    dq.popleft()
                new[j] = max(new[j], dq[0][1] + k * v)
                j += w
                k += 1
        dp = new
    return str(max(dp))


def brute_mqpack(s):
    lines = s.strip().split('\n')
    n, m = map(int, lines[0].split())
    if n > 20 or m > 2000:         # 三重循环太大，跳过对拍
        return None
    dp = [0] * (m + 1)
    for ln in lines[1:1 + n]:
        w, v, c = map(int, ln.split())
        for _ in range(c):
            for j in range(m, w - 1, -1):
                dp[j] = max(dp[j], dp[j - w] + v)
    return str(max(dp))


problem(PROBLEMS,
        title='单调队列优化多重背包',
        diff='省选/NOI-',
        tags=['动态规划', '队列', '数学'],
        src='参考：洛谷 P1776 宝物筛选（加强）',
        desc='有 $n$ 种物品，第 $i$ 种重量 $w_i$、价值 $v_i$、数量 $c_i$，背包容量为 $m$。\n\n'
             '本题数据范围较大，把数量拆成二进制仍然可能超时，请用**单调队列**把复杂度优化到 $O(nm)$。',
        inp='第一行两个正整数 $n, m$（$1 \\le n \\le 100$，$1 \\le m \\le 10^4$）。\n\n'
            '接下来 $n$ 行，每行三个正整数 $w_i, v_i, c_i$（$w_i \\le 100$，$v_i \\le 100$，$c_i \\le 100$）。',
        out='一个整数，表示最大总价值。',
        hint='按重量 $w$ 把容量分成 $w$ 组余数，每组内 `dp[j] = max(dp[j-k*w] + k*v)`，'
             '把式子改写成 `(dp[j-k*w] - k*v) + k*v`，括号内就是一个滑动窗口最大值，用单调队列维护。',
        sample=('2 10\n5 10 1\n3 4 3', '12'),
        gen=gen_mqpack,
        solve=solve_mqpack,
        brute=brute_mqpack)
