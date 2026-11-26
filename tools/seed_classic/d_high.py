# -*- coding: utf-8 -*-
"""普及+/提高 16 题：背包、线性 DP、区间 DP、最短路、生成树、二分答案、字符串匹配。"""
import heapq
from collections import deque

from .spec import problem

PROBLEMS = []


# ------------------------------------------------------------------ 1
def gen_knapsack(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(1, 12)
        m = rnd.randint(1, 30)
        rows = ['%d %d' % (n, m)]
        for _ in range(n):
            rows.append('%d %d' % (rnd.randint(1, 10), rnd.randint(1, 20)))
        out.append('\n'.join(rows))
    n, m = 100, 1000
    rows = ['%d %d' % (n, m)]
    for _ in range(n):
        rows.append('%d %d' % (rnd.randint(1, 100), rnd.randint(1, 1000)))
    out.append('\n'.join(rows))
    out.append('3 10\n5 10\n4 40\n6 30')
    return out


def solve_knapsack(s):
    lines = s.strip().split('\n')
    n, m = map(int, lines[0].split())
    dp = [0] * (m + 1)
    for ln in lines[1:1 + n]:
        w, v = map(int, ln.split())
        for j in range(m, w - 1, -1):
            if dp[j - w] + v > dp[j]:
                dp[j] = dp[j - w] + v
    return str(dp[m])


def brute_knapsack(s):
    lines = s.strip().split('\n')
    n, m = map(int, lines[0].split())
    if n > 20:                     # 数据太大，2^n 枚举不现实，跳过对拍
        return None
    items = [tuple(map(int, ln.split())) for ln in lines[1:1 + n]]
    best = 0
    for mask in range(1 << n):
        w = v = 0
        for i in range(n):
            if mask >> i & 1:
                w += items[i][0]
                v += items[i][1]
        if w <= m:
            best = max(best, v)
    return str(best)


problem(PROBLEMS,
        title='01 背包（采药）',
        diff='普及+/提高',
        tags=['动态规划'],
        src='参考：洛谷 P1048 采药',
        desc='山洞里有 $n$ 株草药，采每一株都需要一些时间，每一株也有它的价值。'
             '你只有 $m$ 的时间，同一株草药只能采一次。求能获得的最大总价值。',
        inp='第一行两个正整数 $n, m$（$1 \\le n \\le 100$，$1 \\le m \\le 1000$）。\n\n'
            '接下来 $n$ 行，每行两个正整数 $w_i, v_i$（$1 \\le w_i \\le 100$，$1 \\le v_i \\le 1000$），'
            '表示采摘时间和价值。',
        out='一个整数，表示最大总价值。',
        hint='`dp[j]` 表示容量为 $j$ 时的最大价值，内层循环 `j` 必须**从大到小**，这样才能保证每件物品只用一次。',
        sample=('3 10\n5 10\n4 40\n6 30', '70'),
        gen=gen_knapsack,
        solve=solve_knapsack,
        brute=brute_knapsack)


# ------------------------------------------------------------------ 2
def gen_fullpack(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(1, 10)
        m = rnd.randint(1, 30)
        rows = ['%d %d' % (n, m)]
        for _ in range(n):
            rows.append('%d %d' % (rnd.randint(1, 10), rnd.randint(1, 20)))
        out.append('\n'.join(rows))
    n, m = 50, 1000
    rows = ['%d %d' % (n, m)]
    for _ in range(n):
        rows.append('%d %d' % (rnd.randint(1, 100), rnd.randint(1, 1000)))
    out.append('\n'.join(rows))
    out.append('2 10\n5 10\n3 4')
    return out


def solve_fullpack(s):
    lines = s.strip().split('\n')
    n, m = map(int, lines[0].split())
    dp = [0] * (m + 1)
    for ln in lines[1:1 + n]:
        w, v = map(int, ln.split())
        for j in range(w, m + 1):
            if dp[j - w] + v > dp[j]:
                dp[j] = dp[j - w] + v
    return str(dp[m])


problem(PROBLEMS,
        title='完全背包（疯狂的采药）',
        diff='普及+/提高',
        tags=['动态规划'],
        src='参考：洛谷 P1616 疯狂的采药',
        desc='和 01 背包类似，但这次每种草药都有无限多株，可以反复采摘。求在时间 $m$ 内能获得的最大总价值。',
        inp='第一行两个正整数 $n, m$（$1 \\le n \\le 100$，$1 \\le m \\le 1000$）。\n\n'
            '接下来 $n$ 行，每行两个正整数 $w_i, v_i$（$1 \\le w_i \\le 100$，$1 \\le v_i \\le 1000$）。',
        out='一个整数，表示最大总价值。',
        hint='与 01 背包唯一的区别：内层循环 `j` **从小到大**，这样同一件物品可以被重复选用。',
        sample=('2 10\n5 10\n3 4', '20'),
        gen=gen_fullpack,
        solve=solve_fullpack)


# ------------------------------------------------------------------ 3
def gen_multipack(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(1, 8)
        m = rnd.randint(1, 25)
        rows = ['%d %d' % (n, m)]
        for _ in range(n):
            rows.append('%d %d %d' % (rnd.randint(1, 8), rnd.randint(1, 15), rnd.randint(1, 4)))
        out.append('\n'.join(rows))
    n, m = 50, 500
    rows = ['%d %d' % (n, m)]
    for _ in range(n):
        rows.append('%d %d %d' % (rnd.randint(1, 50), rnd.randint(1, 100), rnd.randint(1, 20)))
    out.append('\n'.join(rows))
    out.append('2 10\n5 10 1\n3 4 3')
    return out


def solve_multipack(s):
    lines = s.strip().split('\n')
    n, m = map(int, lines[0].split())
    items = []
    for ln in lines[1:1 + n]:
        w, v, c = map(int, ln.split())
        k = 1
        while c > 0:
            take = min(k, c)
            items.append((w * take, v * take))
            c -= take
            k *= 2
    dp = [0] * (m + 1)
    for w, v in items:
        for j in range(m, w - 1, -1):
            if dp[j - w] + v > dp[j]:
                dp[j] = dp[j - w] + v
    return str(dp[m])


def brute_multipack(s):
    lines = s.strip().split('\n')
    n, m = map(int, lines[0].split())
    items = [tuple(map(int, ln.split())) for ln in lines[1:1 + n]]
    dp = [0] * (m + 1)
    for w, v, c in items:
        for _ in range(c):
            for j in range(m, w - 1, -1):
                if dp[j - w] + v > dp[j]:
                    dp[j] = dp[j - w] + v
    return str(dp[m])


problem(PROBLEMS,
        title='多重背包',
        diff='普及+/提高',
        tags=['动态规划', '枚举'],
        src='参考：洛谷 P1776 宝物筛选',
        desc='有 $n$ 种物品，第 $i$ 种物品重量 $w_i$、价值 $v_i$、数量 $c_i$。背包容量为 $m$，'
             '每种物品最多取 $c_i$ 件。求最大总价值。',
        inp='第一行两个正整数 $n, m$（$1 \\le n \\le 100$，$1 \\le m \\le 1000$）。\n\n'
            '接下来 $n$ 行，每行三个正整数 $w_i, v_i, c_i$（$w_i \\le 100$，$v_i \\le 1000$，$c_i \\le 100$）。',
        out='一个整数，表示最大总价值。',
        hint='把 $c_i$ 拆成 $1, 2, 4, \\ldots$ 的二进制组合，再按 01 背包处理，复杂度从 $O(m\\sum c)$ 降到 $O(m\\log c)$。',
        sample=('2 10\n5 10 1\n3 4 3', '12'),
        gen=gen_multipack,
        solve=solve_multipack,
        brute=brute_multipack)


# ------------------------------------------------------------------ 4
def gen_lis(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(1, 20)
        out.append('%d\n%s' % (n, ' '.join(str(rnd.randint(1, 30)) for _ in range(n))))
    n = 2000
    out.append('%d\n%s' % (n, ' '.join(str(rnd.randint(1, 10 ** 6)) for _ in range(n))))
    out.append('8\n10 9 2 5 3 7 101 18')
    return out


def solve_lis(s):
    parts = s.split()
    n = int(parts[0])
    a = [int(x) for x in parts[1:1 + n]]
    tails = []
    import bisect
    for x in a:
        p = bisect.bisect_left(tails, x)
        if p == len(tails):
            tails.append(x)
        else:
            tails[p] = x
    return str(len(tails))


def brute_lis(s):
    parts = s.split()
    n = int(parts[0])
    a = [int(x) for x in parts[1:1 + n]]
    dp = [1] * n
    for i in range(n):
        for j in range(i):
            if a[j] < a[i]:
                dp[i] = max(dp[i], dp[j] + 1)
    return str(max(dp))


problem(PROBLEMS,
        title='最长上升子序列',
        diff='普及+/提高',
        tags=['动态规划', '二分'],
        src='参考：洛谷 P1020 导弹拦截（第一问）',
        desc='给定一个长度为 $n$ 的序列，求最长**严格上升**子序列的长度。\n\n'
             '子序列不要求连续，但要保持原来的先后顺序。例如 `10 9 2 5 3 7 101 18` 的答案是 4（`2 3 7 101`）。',
        inp='第一行一个正整数 $n$（$1 \\le n \\le 2000$）。\n\n'
            '第二行 $n$ 个整数（$|a_i| \\le 10^9$）。',
        out='一个整数，表示最长上升子序列的长度。',
        hint='朴素做法 $O(n^2)$；更快的做法是维护一个「长度为 $i$ 的上升子序列的最小结尾」数组，'
             '用二分更新，$O(n\\log n)$。',
        sample=('8\n10 9 2 5 3 7 101 18', '4'),
        gen=gen_lis,
        solve=solve_lis,
        brute=brute_lis)


# ------------------------------------------------------------------ 5
def gen_lcs(rnd):
    out = []
    pool = 'abcde'
    for _ in range(3):
        a = ''.join(rnd.choice(pool) for _ in range(rnd.randint(1, 10)))
        b = ''.join(rnd.choice(pool) for _ in range(rnd.randint(1, 10)))
        out.append('%s\n%s' % (a, b))
    a = ''.join(rnd.choice(pool) for _ in range(300))
    b = ''.join(rnd.choice(pool) for _ in range(300))
    out.append('%s\n%s' % (a, b))
    out.append('abcde\nace')
    return out


def solve_lcs(s):
    lines = s.strip().split('\n')
    a, b = lines[0], lines[1]
    prev = [0] * (len(b) + 1)
    for i in range(1, len(a) + 1):
        cur = [0] * (len(b) + 1)
        for j in range(1, len(b) + 1):
            if a[i - 1] == b[j - 1]:
                cur[j] = prev[j - 1] + 1
            else:
                cur[j] = max(prev[j], cur[j - 1])
        prev = cur
    return str(prev[-1])


def brute_lcs(s):
    lines = s.strip().split('\n')
    a, b = lines[0], lines[1]
    memo = {}

    def f(i, j):
        if i == 0 or j == 0:
            return 0
        key = i * 100003 + j
        if key in memo:
            return memo[key]
        if a[i - 1] == b[j - 1]:
            r = f(i - 1, j - 1) + 1
        else:
            r = max(f(i - 1, j), f(i, j - 1))
        memo[key] = r
        return r

    return str(f(len(a), len(b)))


problem(PROBLEMS,
        title='最长公共子序列',
        diff='普及+/提高',
        tags=['动态规划', '字符串'],
        src='参考：洛谷 P1439 最长公共子序列',
        desc='给定两个字符串 $A$ 和 $B$，求它们的最长公共子序列长度。\n\n'
             '公共子序列不要求连续，但字符的先后顺序必须保持一致。',
        inp='两行，每行一个由小写字母组成的字符串，长度不超过 1000。',
        out='一个整数，表示最长公共子序列的长度。',
        hint='`dp[i][j]` 表示 $A$ 前 $i$ 个字符与 $B$ 前 $j$ 个字符的答案；'
             '字符相同就取左上角加一，否则取上方和左方的较大值。',
        sample=('abcde\nace', '3'),
        gen=gen_lcs,
        solve=solve_lcs,
        brute=brute_lcs)


# ------------------------------------------------------------------ 6
def gen_edit(rnd):
    out = []
    pool = 'abc'
    for _ in range(3):
        a = ''.join(rnd.choice(pool) for _ in range(rnd.randint(1, 8)))
        b = ''.join(rnd.choice(pool) for _ in range(rnd.randint(1, 8)))
        out.append('%s\n%s' % (a, b))
    out.append('kitten\nsitting')
    out.append('abc\nabc')
    return out


def solve_edit(s):
    lines = s.strip().split('\n')
    a, b = lines[0], lines[1]
    m, n = len(a), len(b)
    prev = list(range(n + 1))
    for i in range(1, m + 1):
        cur = [i] + [0] * n
        for j in range(1, n + 1):
            if a[i - 1] == b[j - 1]:
                cur[j] = prev[j - 1]
            else:
                cur[j] = min(prev[j], cur[j - 1], prev[j - 1]) + 1
        prev = cur
    return str(prev[n])


problem(PROBLEMS,
        title='编辑距离',
        diff='普及+/提高',
        tags=['动态规划', '字符串'],
        src='参考：洛谷 P2758 编辑距离',
        desc='一次操作可以把一个字符**插入**、**删除**或**替换**成另一个字符。\n\n'
             '给定两个字符串 $A$ 和 $B$，求把 $A$ 变成 $B$ 所需的最少操作次数。',
        inp='两行，每行一个长度不超过 500 的字符串（只含小写字母）。',
        out='一个整数，表示最少操作次数。',
        hint='`dp[i][j]` 表示 $A$ 前 $i$ 个字符变成 $B$ 前 $j$ 个字符的最少操作数；'
             '相同则直接继承，不同则从「删、插、换」三种转移取最小再加一。',
        sample=('kitten\nsitting', '3'),
        gen=gen_edit,
        solve=solve_edit)


# ------------------------------------------------------------------ 7
def gen_triangle(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(1, 6)
        rows = [str(n)]
        for i in range(1, n + 1):
            rows.append(' '.join(str(rnd.randint(0, 9)) for _ in range(i)))
        out.append('\n'.join(rows))
    n = 100
    rows = [str(n)]
    for i in range(1, n + 1):
        rows.append(' '.join(str(rnd.randint(0, 99)) for _ in range(i)))
    out.append('\n'.join(rows))
    out.append('3\n1\n2 3\n4 5 6')
    return out


def solve_triangle(s):
    lines = s.strip().split('\n')
    n = int(lines[0])
    rows = [list(map(int, lines[1 + i].split())) for i in range(n)]
    for i in range(n - 2, -1, -1):
        for j in range(i + 1):
            rows[i][j] += max(rows[i + 1][j], rows[i + 1][j + 1])
    return str(rows[0][0])


problem(PROBLEMS,
        title='数字三角形',
        diff='普及+/提高',
        tags=['动态规划'],
        src='参考：洛谷 P1216 数字三角形',
        desc='给定一个 $n$ 层的数字三角形，从顶部出发，每次可以走到左下方或右下方的数，一直走到最底层。\n\n'
             '求经过的数字之和的最大值。',
        inp='第一行一个正整数 $n$（$1 \\le n \\le 100$）。\n\n'
            '接下来 $n$ 行，第 $i$ 行有 $i$ 个整数（$0 \\le a_{ij} \\le 99$）。',
        out='一个整数，表示最大路径和。',
        hint='从下往上推：`a[i][j] += max(a[i+1][j], a[i+1][j+1])`，最后 `a[0][0]` 就是答案。',
        sample=('3\n1\n2 3\n4 5 6', '10'),
        gen=gen_triangle,
        solve=solve_triangle)


# ------------------------------------------------------------------ 8
def gen_stone(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(2, 10)
        out.append('%d\n%s' % (n, ' '.join(str(rnd.randint(1, 20)) for _ in range(n))))
    n = 100
    out.append('%d\n%s' % (n, ' '.join(str(rnd.randint(1, 100)) for _ in range(n))))
    out.append('4\n1 3 5 2')
    return out


def solve_stone(s):
    parts = s.split()
    n = int(parts[0])
    a = [int(x) for x in parts[1:1 + n]]
    pre = [0] * (n + 1)
    for i in range(n):
        pre[i + 1] = pre[i] + a[i]
    inf = 10 ** 18
    dp = [[0] * n for _ in range(n)]
    for length in range(2, n + 1):
        for i in range(n - length + 1):
            j = i + length - 1
            dp[i][j] = min(dp[i][k] + dp[k + 1][j] for k in range(i, j)) + pre[j + 1] - pre[i]
    return str(dp[0][n - 1])


problem(PROBLEMS,
        title='石子合并',
        diff='普及+/提高',
        tags=['动态规划', '前缀和'],
        src='参考：洛谷 P1775 石子合并（弱化版）',
        desc='有 $n$ 堆石子排成一排，第 $i$ 堆有 $a_i$ 个石子。每次可以把**相邻**的两堆合并成一堆，'
             '消耗的体力等于两堆石子数之和。\n\n'
             '把所有石子合并成一堆，最少需要消耗多少体力？',
        inp='第一行一个正整数 $n$（$1 \\le n \\le 100$）。\n\n'
            '第二行 $n$ 个正整数（$1 \\le a_i \\le 100$）。',
        out='一个整数，表示最小体力消耗。',
        hint='区间 DP：`dp[i][j]` 表示把第 $i$ 到第 $j$ 堆合并成一堆的最小代价，'
             '枚举分割点 $k$，加上这段石子总数（用前缀和 $O(1)$ 求出）。',
        sample=('4\n1 3 5 2', '22'),
        gen=gen_stone,
        solve=solve_stone)


# ------------------------------------------------------------------ 9
def gen_dij(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(2, 12)
        m = rnd.randint(1, 20)
        rows = ['%d %d' % (n, m)]
        for _ in range(m):
            a = rnd.randint(1, n)
            b = rnd.randint(1, n)
            while b == a:
                b = rnd.randint(1, n)
            rows.append('%d %d %d' % (a, b, rnd.randint(1, 20)))
        out.append('\n'.join(rows))
    n, m = 1000, 5000
    rows = ['%d %d' % (n, m)]
    for _ in range(m):
        a = rnd.randint(1, n)
        b = rnd.randint(1, n)
        while b == a:
            b = rnd.randint(1, n)
        rows.append('%d %d %d' % (a, b, rnd.randint(1, 1000)))
    out.append('\n'.join(rows))
    out.append('4 4\n1 2 1\n2 3 2\n1 3 5\n3 4 1')
    return out


def solve_dij(s):
    lines = s.strip().split('\n')
    n, m = map(int, lines[0].split())
    adj = [[] for _ in range(n + 1)]
    for ln in lines[1:1 + m]:
        a, b, w = map(int, ln.split())
        adj[a].append((b, w))
    INF = 10 ** 18
    dist = [INF] * (n + 1)
    dist[1] = 0
    pq = [(0, 1)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                heapq.heappush(pq, (nd, v))
    return '-1' if dist[n] >= INF else str(dist[n])


problem(PROBLEMS,
        title='单源最短路（Dijkstra）',
        diff='普及+/提高',
        tags=['图论', '最短路', '队列'],
        src='参考：洛谷 P4779 单源最短路径',
        desc='给定一个 $n$ 个点、$m$ 条边的**有向图**，边权都是非负整数。求从 1 号点到 $n$ 号点的最短距离。',
        inp='第一行两个正整数 $n, m$（$1 \\le n \\le 1000$，$0 \\le m \\le 5000$）。\n\n'
            '接下来 $m$ 行，每行三个正整数 $u, v, w$（$1 \\le w \\le 10^3$），表示一条 $u \\to v$ 的边。',
        out='一个整数，表示最短距离；如果无法到达，输出 `-1`。',
        hint='用堆优化的 Dijkstra：每次取出距离最小的未确定点，松弛它的所有出边。边权非负才能这样贪心。',
        sample=('4 4\n1 2 1\n2 3 2\n1 3 5\n3 4 1', '4'),
        gen=gen_dij,
        solve=solve_dij)


# ------------------------------------------------------------------ 10
def gen_floyd(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(1, 6)
        edges = []
        for _ in range(rnd.randint(0, 8)):
            a, b = rnd.randint(1, n), rnd.randint(1, n)
            if a != b:
                edges.append('%d %d %d' % (a, b, rnd.randint(1, 20)))
        rows = ['%d %d' % (n, len(edges))] + edges
        q = 4
        rows.append(str(q))
        for _ in range(q):
            rows.append('%d %d' % (rnd.randint(1, n), rnd.randint(1, n)))
        out.append('\n'.join(rows))

    n = 100
    edges = []
    for _ in range(400):
        a, b = rnd.randint(1, n), rnd.randint(1, n)
        if a != b:
            edges.append('%d %d %d' % (a, b, rnd.randint(1, 1000)))
    rows = ['%d %d' % (n, len(edges))] + edges
    q = 100
    rows.append(str(q))
    for _ in range(q):
        rows.append('%d %d' % (rnd.randint(1, n), rnd.randint(1, n)))
    out.append('\n'.join(rows))
    out.append('3 3\n1 2 4\n2 3 5\n1 3 20\n2\n1 3\n1 2')
    return out


def solve_floyd(s):
    lines = s.strip().split('\n')
    n, m = map(int, lines[0].split())
    INF = 10 ** 15
    d = [[INF] * (n + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        d[i][i] = 0
    for ln in lines[1:1 + m]:
        a, b, w = map(int, ln.split())
        if w < d[a][b]:
            d[a][b] = d[b][a] = w
    for k in range(1, n + 1):
        dk = d[k]
        for i in range(1, n + 1):
            di = d[i]
            dik = di[k]
            if dik >= INF:
                continue
            for j in range(1, n + 1):
                nd = dik + dk[j]
                if nd < di[j]:
                    di[j] = nd
    q = int(lines[1 + m])
    res = []
    for ln in lines[2 + m:2 + m + q]:
        a, b = map(int, ln.split())
        res.append('-1' if d[a][b] >= INF else str(d[a][b]))
    return '\n'.join(res)


problem(PROBLEMS,
        title='多源最短路（Floyd）',
        diff='普及+/提高',
        tags=['图论', '最短路', '动态规划'],
        src='参考：洛谷 P2910 寻宝之路',
        desc='给定一个 $n$ 个点的**无向图**，边权为正整数，可能有重边。回答 $q$ 次询问：两点之间的最短距离。',
        inp='第一行两个整数 $n, m$（$1 \\le n \\le 100$，$0 \\le m \\le 5000$）。\n\n'
            '接下来 $m$ 行，每行三个正整数 $u, v, w$（$1 \\le w \\le 10^4$）。\n\n'
            '接下来一行一个正整数 $q$（$1 \\le q \\le 100$）。\n\n'
            '接下来 $q$ 行，每行两个整数 $a, b$。',
        out='共 $q$ 行，每行一个整数，表示最短距离；不可达输出 `-1`。约定自己到自己的距离为 0。',
        hint='三重循环：`for k: for i: for j: d[i][j] = min(d[i][j], d[i][k] + d[k][j])`。'
             '把 $k$ 放在最外层是正确性的关键。',
        sample=('3 3\n1 2 4\n2 3 5\n1 3 20\n2\n1 3\n1 2', '9\n4'),
        gen=gen_floyd,
        solve=solve_floyd)


# ------------------------------------------------------------------ 11
def gen_kruskal(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(2, 8)
        m = rnd.randint(n - 1, 15)
        rows = ['%d %d' % (n, m)]
        for _ in range(m):
            a = rnd.randint(1, n)
            b = rnd.randint(1, n)
            while b == a:
                b = rnd.randint(1, n)
            rows.append('%d %d %d' % (a, b, rnd.randint(1, 20)))
        out.append('\n'.join(rows))
    n, m = 1000, 5000
    rows = ['%d %d' % (n, m)]
    for _ in range(m):
        a = rnd.randint(1, n)
        b = rnd.randint(1, n)
        while b == a:
            b = rnd.randint(1, n)
        rows.append('%d %d %d' % (a, b, rnd.randint(1, 1000)))
    out.append('\n'.join(rows))
    out.append('4 5\n1 2 1\n2 3 2\n3 4 3\n1 4 10\n1 3 4')
    return out


def solve_kruskal(s):
    lines = s.strip().split('\n')
    n, m = map(int, lines[0].split())
    edges = []
    for ln in lines[1:1 + m]:
        a, b, w = map(int, ln.split())
        edges.append((w, a, b))
    edges.sort()
    par = list(range(n + 1))

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x

    total, used = 0, 0
    for w, a, b in edges:
        ra, rb = find(a), find(b)
        if ra != rb:
            par[ra] = rb
            total += w
            used += 1
            if used == n - 1:
                break
    return str(total) if used == n - 1 else 'No'


problem(PROBLEMS,
        title='最小生成树（Kruskal）',
        diff='普及+/提高',
        tags=['图论', '并查集', '贪心', '排序'],
        src='参考：洛谷 P3366 最小生成树',
        desc='给定一个 $n$ 个点、$m$ 条边的无向连通图（可能有重边和自环），求最小生成树的边权之和。\n\n'
             '最小生成树是用 $n-1$ 条边把所有点连通、且总权值最小的方案。',
        inp='第一行两个正整数 $n, m$（$2 \\le n \\le 1000$，$n-1 \\le m \\le 5000$）。\n\n'
            '接下来 $m$ 行，每行三个正整数 $u, v, w$（$1 \\le w \\le 10^4$）。',
        out='一个整数，表示最小生成树的权值和；如果图不连通，输出 `No`。',
        hint='把边按权值排序，从小到大尝试加入；用并查集判断两个端点是否已经连通，成环就跳过。',
        sample=('4 5\n1 2 1\n2 3 2\n3 4 3\n1 4 10\n1 3 4', '6'),
        gen=gen_kruskal,
        solve=solve_kruskal)


# ------------------------------------------------------------------ 12
def gen_diameter(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(2, 10)
        rows = [str(n)]
        for i in range(2, n + 1):
            rows.append('%d %d' % (rnd.randint(1, i - 1), i))
        out.append('\n'.join(rows))
    n = 50000
    rows = [str(n)]
    for i in range(2, n + 1):
        rows.append('%d %d' % (rnd.randint(max(1, i - 5), i - 1), i))
    out.append('\n'.join(rows))
    out.append('5\n1 2\n2 3\n3 4\n4 5')
    return out


def solve_diameter(s):
    lines = s.strip().split('\n')
    n = int(lines[0])
    adj = [[] for _ in range(n + 1)]
    for ln in lines[1:1 + n - 1]:
        a, b = map(int, ln.split())
        adj[a].append(b)
        adj[b].append(a)

    def far(src):
        dist = [-1] * (n + 1)
        dist[src] = 0
        q = deque([src])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if dist[v] < 0:
                    dist[v] = dist[u] + 1
                    q.append(v)
        best = max(range(1, n + 1), key=lambda x: dist[x])
        return best, dist[best]

    u, _ = far(1)
    _, d = far(u)
    return str(d)


def brute_diameter(s):
    lines = s.strip().split('\n')
    n = int(lines[0])
    if n > 2000:                   # O(n^2) 太大，跳过对拍
        return None
    adj = [[] for _ in range(n + 1)]
    for ln in lines[1:1 + n - 1]:
        a, b = map(int, ln.split())
        adj[a].append(b)
        adj[b].append(a)
    best = 0
    for i in range(1, n + 1):
        dist = [-1] * (n + 1)
        dist[i] = 0
        q = deque([i])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if dist[v] < 0:
                    dist[v] = dist[u] + 1
                    q.append(v)
        best = max(best, max(dist))
    return str(best)


problem(PROBLEMS,
        title='树的直径',
        diff='普及+/提高',
        tags=['树', '搜索', '图论'],
        src='参考：洛谷 P3304 树的直径',
        desc='给定一棵有 $n$ 个结点的无向树，求它的直径长度（树上最远两点之间的边数）。',
        inp='第一行一个正整数 $n$（$2 \\le n \\le 10^5$）。\n\n'
            '接下来 $n-1$ 行，每行两个整数 $u, v$，表示一条边。',
        out='一个整数，表示直径长度。',
        hint='从任意点出发 BFS 找到最远的点 $u$，再从 $u$ 出发 BFS，最远的距离就是直径。',
        sample=('5\n1 2\n2 3\n3 4\n4 5', '4'),
        gen=gen_diameter,
        solve=solve_diameter,
        brute=brute_diameter)


# ------------------------------------------------------------------ 13
def gen_cut(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(1, 10)
        out.append('%d %d\n%s' % (n, rnd.randint(1, 50),
                                  ' '.join(str(rnd.randint(1, 30)) for _ in range(n))))
    n = 50000
    heights = ' '.join(str(rnd.randint(1, 10 ** 9)) for _ in range(n))
    out.append('%d %d\n%s' % (n, 10 ** 12, heights))
    out.append('4 7\n20 15 10 17')
    return out


def solve_cut(s):
    parts = s.split()
    n, need = int(parts[0]), int(parts[1])
    h = [int(x) for x in parts[2:2 + n]]
    lo, hi = 0, max(h)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        total = sum(x - mid for x in h if x > mid)
        if total >= need:
            lo = mid
        else:
            hi = mid - 1
    return str(lo)


problem(PROBLEMS,
        title='砍树',
        diff='普及+/提高',
        tags=['二分', '贪心'],
        src='参考：洛谷 P1873 砍树',
        desc='有 $n$ 棵树，第 $i$ 棵高 $h_i$。设定一个伐木高度 $H$：所有高于 $H$ 的树被锯掉上半部分，'
             '得到的木材总量为 $\\sum \\max(0, h_i - H)$。\n\n'
             '希望得到至少 $m$ 单位的木材，求最大的 $H$。',
        inp='第一行两个正整数 $n, m$（$1 \\le n \\le 10^5$，$1 \\le m \\le 10^{12}$）。\n\n'
            '第二行 $n$ 个正整数 $h_i$（$1 \\le h_i \\le 10^9$）。',
        out='一个整数，表示最大的 $H$。',
        hint='答案具有单调性：$H$ 越大得到的木材越少。二分 $H$，每次 $O(n)$ 验证，总复杂度 $O(n\\log h)$。',
        sample=('4 7\n20 15 10 17', '15'),
        gen=gen_cut,
        solve=solve_cut)


# ------------------------------------------------------------------ 14
def gen_fruit(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(1, 10)
        out.append('%d\n%s' % (n, ' '.join(str(rnd.randint(1, 20)) for _ in range(n))))
    n = 10000
    out.append('%d\n%s' % (n, ' '.join(str(rnd.randint(1, 10 ** 4)) for _ in range(n))))
    out.append('4\n1 2 3 4')
    return out


def solve_fruit(s):
    parts = s.split()
    n = int(parts[0])
    heap = [int(x) for x in parts[1:1 + n]]
    heapq.heapify(heap)
    total = 0
    while len(heap) > 1:
        a = heapq.heappop(heap)
        b = heapq.heappop(heap)
        total += a + b
        heapq.heappush(heap, a + b)
    return str(total)


def brute_fruit(s):
    parts = s.split()
    n = int(parts[0])
    if n > 2000:                   # O(n^2) 太大，跳过对拍
        return None
    a = [int(x) for x in parts[1:1 + n]]
    total = 0
    while len(a) > 1:
        a.sort()
        x = a.pop(0) + a.pop(0)
        total += x
        a.append(x)
    return str(total)


problem(PROBLEMS,
        title='合并果子',
        diff='普及+/提高',
        tags=['贪心', '队列', '树'],
        src='参考：洛谷 P1090 合并果子',
        desc='有 $n$ 堆果子，每次可以合并两堆，消耗的体力等于两堆果子数之和。\n\n'
             '把所有果子合并成一堆，最少需要消耗多少体力？',
        inp='第一行一个正整数 $n$（$1 \\le n \\le 10^5$）。\n\n'
            '第二行 $n$ 个正整数（$1 \\le a_i \\le 10^4$）。',
        out='一个整数，表示最小体力消耗。',
        hint='每次合并最小的两堆，用最小堆维护。这是哈夫曼树的构造过程，贪心正确。',
        sample=('4\n1 2 3 4', '19'),
        gen=gen_fruit,
        solve=solve_fruit,
        brute=brute_fruit)


# ------------------------------------------------------------------ 15
def gen_bigraph(rnd):
    out = []
    for _ in range(4):
        n = rnd.randint(2, 10)
        edges = []
        for _ in range(rnd.randint(0, 12)):
            a = rnd.randint(1, n)
            b = rnd.randint(1, n)
            if a != b:
                edges.append('%d %d' % (a, b))
        out.append('%d %d\n%s' % (n, len(edges), '\n'.join(edges)))
    out.append('4 4\n1 2\n2 3\n3 4\n4 1')
    return out


def solve_bigraph(s):
    lines = s.strip().split('\n')
    n, m = map(int, lines[0].split())
    adj = [[] for _ in range(n + 1)]
    for ln in lines[1:1 + m]:
        a, b = map(int, ln.split())
        adj[a].append(b)
        adj[b].append(a)
    color = [-1] * (n + 1)
    for s0 in range(1, n + 1):
        if color[s0] >= 0:
            continue
        color[s0] = 0
        q = deque([s0])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if color[v] < 0:
                    color[v] = color[u] ^ 1
                    q.append(v)
                elif color[v] == color[u]:
                    return 'No'
    return 'Yes'


problem(PROBLEMS,
        title='二分图判定',
        diff='普及+/提高',
        tags=['图论', '搜索', '队列'],
        src='参考：洛谷 P1330 封锁阳光大学',
        desc='如果一个无向图的点可以分成两个集合，使得每条边的两个端点分别属于不同的集合，'
             '这个图就叫**二分图**。判断给定的图是不是二分图。',
        inp='第一行两个整数 $n, m$（$1 \\le n \\le 10^5$，$0 \\le m \\le 2 \\times 10^5$）。\n\n'
            '接下来 $m$ 行，每行两个整数 $u, v$，表示一条无向边（可能有重边，无自环）。',
        out='是二分图输出 `Yes`，否则输出 `No`。',
        hint='BFS 染色：起点染 0，邻居染 1，再邻居染 0……如果遇到一条边两端同色，就不是二分图。'
             '图可能不连通，每个连通块都要检查。',
        sample=('4 4\n1 2\n2 3\n3 4\n4 1', 'Yes'),
        gen=gen_bigraph,
        solve=solve_bigraph)


# ------------------------------------------------------------------ 16
def gen_kmp(rnd):
    out = []
    pool = 'ab'
    for _ in range(4):
        t = ''.join(rnd.choice(pool) for _ in range(rnd.randint(5, 30)))
        p = ''.join(rnd.choice(pool) for _ in range(rnd.randint(1, 3)))
        out.append('%s\n%s' % (t, p))
    t = 'a' * 50000 + 'b' + 'a' * 49999
    out.append('%s\n%s' % (t, 'ab'))
    return out


def solve_kmp(s):
    lines = s.strip().split('\n')
    t, p = lines[0], lines[1]
    m = len(p)
    nxt = [0] * m
    j = 0
    for i in range(1, m):
        while j and p[i] != p[j]:
            j = nxt[j - 1]
        if p[i] == p[j]:
            j += 1
        nxt[i] = j
    res = []
    j = 0
    for i, ch in enumerate(t):
        while j and ch != p[j]:
            j = nxt[j - 1]
        if ch == p[j]:
            j += 1
        if j == m:
            res.append(str(i - m + 2))
            j = nxt[j - 1]
    return '\n'.join(res) if res else '-1'


def brute_kmp(s):
    lines = s.strip().split('\n')
    t, p = lines[0], lines[1]
    res = []
    start = 0
    while True:
        k = t.find(p, start)
        if k < 0:
            break
        res.append(str(k + 1))
        start = k + 1
    return '\n'.join(res) if res else '-1'


problem(PROBLEMS,
        title='字符串匹配（KMP）',
        diff='普及+/提高',
        tags=['字符串', '分治', '思维'],
        src='参考：洛谷 P3375 字符串匹配',
        desc='给定一个文本串 $T$ 和一个模式串 $P$，找出 $P$ 在 $T$ 中所有出现的位置（允许重叠）。\n\n'
             '直接用 `find` 逐个匹配在极端数据下会退化，请实现 $O(|T|+|P|)$ 的 KMP 算法。',
        inp='第一行一个字符串 $T$，第二行一个字符串 $P$，长度均不超过 $10^5$，只含小写字母。',
        out='每行一个整数，表示匹配的起始位置（从 1 开始，按从小到大排列）；如果没有匹配，输出 `-1`。',
        hint='先求 `next` 数组（最长相等前后缀），匹配失败时让模式串指针回跳到 `next[j-1]`，避免文本串指针回退。',
        sample=('ababab\nab', '1\n3\n5'),
        gen=gen_kmp,
        solve=solve_kmp,
        brute=brute_kmp)
