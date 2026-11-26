# -*- coding: utf-8 -*-
"""普及/提高- 22 题：前缀和、差分、双指针、贪心、栈队列、搜索、并查集、排序应用。"""
import heapq

from .spec import problem

PROBLEMS = []


# ------------------------------------------------------------------ 1
def gen_prefix(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(1, 20)
        a = [rnd.randint(-100, 100) for _ in range(n)]
        qs = []
        for _ in range(8):
            l = rnd.randint(1, n)
            r = rnd.randint(l, n)
            qs.append('%d %d' % (l, r))
        out.append('%d %d\n%s\n%s' % (n, len(qs), ' '.join(map(str, a)), '\n'.join(qs)))
    n = 2000
    a = [rnd.randint(-1000, 1000) for _ in range(n)]
    qs = []
    for _ in range(2000):
        l = rnd.randint(1, n)
        r = rnd.randint(l, n)
        qs.append('%d %d' % (l, r))
    out.append('%d %d\n%s\n%s' % (n, len(qs), ' '.join(map(str, a)), '\n'.join(qs)))
    out.append('3 3\n1 2 3\n1 1\n2 2\n3 3')
    return out


def solve_prefix(s):
    lines = s.strip().split('\n')
    n, q = map(int, lines[0].split())
    a = list(map(int, lines[1].split()))
    pre = [0] * (n + 1)
    for i in range(n):
        pre[i + 1] = pre[i] + a[i]
    res = []
    for ln in lines[2:2 + q]:
        l, r = map(int, ln.split())
        res.append(str(pre[r] - pre[l - 1]))
    return '\n'.join(res)


def brute_prefix(s):
    lines = s.strip().split('\n')
    n, q = map(int, lines[0].split())
    a = list(map(int, lines[1].split()))
    res = []
    for ln in lines[2:2 + q]:
        l, r = map(int, ln.split())
        res.append(str(sum(a[l - 1:r])))
    return '\n'.join(res)


problem(PROBLEMS,
        title='区间和查询',
        diff='普及/提高-',
        tags=['前缀和', '数学'],
        src='经典前缀和 · 洛谷 P8218 求区间和',
        desc='给定一个长度为 $n$ 的数组，回答 $q$ 次询问：区间 $[l, r]$ 内所有数之和是多少？\n\n'
             '如果每次都从头累加，最坏要做 $O(nq)$ 次运算，请用前缀和把每次询问降到 $O(1)$。',
        inp='第一行两个正整数 $n, q$（$1 \\le n, q \\le 10^5$）。\n\n'
            '第二行 $n$ 个整数，绝对值不超过 $10^4$。\n\n'
            '接下来 $q$ 行，每行两个正整数 $l, r$（$1 \\le l \\le r \\le n$）。',
        out='共 $q$ 行，每行一个整数，表示对应区间的和。',
        hint='令 $S_i = a_1 + \\cdots + a_i$，则区间和为 $S_r - S_{l-1}$。',
        sample=('3 3\n1 2 3\n1 1\n2 2\n3 3', '1\n2\n3'),
        gen=gen_prefix,
        solve=solve_prefix,
        brute=brute_prefix)


# ------------------------------------------------------------------ 2
def gen_diff(rnd):
    out = []
    for _ in range(3):
        n, m = rnd.randint(1, 15), rnd.randint(1, 10)
        a = [rnd.randint(0, 20) for _ in range(n)]
        ops = []
        for _ in range(m):
            l = rnd.randint(1, n)
            r = rnd.randint(l, n)
            ops.append('%d %d %d' % (l, r, rnd.randint(-5, 5)))
        out.append('%d %d\n%s\n%s' % (n, m, ' '.join(map(str, a)), '\n'.join(ops)))
    n, m = 2000, 2000
    a = [0] * n
    ops = []
    for _ in range(m):
        l = rnd.randint(1, n)
        r = rnd.randint(l, n)
        ops.append('%d %d %d' % (l, r, rnd.randint(-100, 100)))
    out.append('%d %d\n%s\n%s' % (n, m, ' '.join(map(str, a)), '\n'.join(ops)))
    out.append('3 2\n1 2 3\n1 2 10\n2 3 -5')
    return out


def solve_diff(s):
    lines = s.strip().split('\n')
    n, m = map(int, lines[0].split())
    a = list(map(int, lines[1].split()))
    d = [0] * (n + 1)
    for ln in lines[2:2 + m]:
        l, r, v = map(int, ln.split())
        d[l - 1] += v
        d[r] -= v
    cur = 0
    res = []
    for i in range(n):
        cur += d[i]
        res.append(str(a[i] + cur))
    return ' '.join(res)


def brute_diff(s):
    lines = s.strip().split('\n')
    n, m = map(int, lines[0].split())
    a = list(map(int, lines[1].split()))
    for ln in lines[2:2 + m]:
        l, r, v = map(int, ln.split())
        for i in range(l - 1, r):
            a[i] += v
    return ' '.join(map(str, a))


problem(PROBLEMS,
        title='区间加法',
        diff='普及/提高-',
        tags=['差分', '数学'],
        src='经典差分 · 洛谷 P2367 语文成绩',
        desc='给定一个长度为 $n$ 的数组，执行 $m$ 次操作，每次把区间 $[l, r]$ 内的所有数加上 $v$。\n\n'
             '输出所有操作结束后的数组。',
        inp='第一行两个正整数 $n, m$（$1 \\le n, m \\le 10^5$）。\n\n'
            '第二行 $n$ 个整数（$|a_i| \\le 10^4$）。\n\n'
            '接下来 $m$ 行，每行三个整数 $l, r, v$（$1 \\le l \\le r \\le n$，$|v| \\le 100$）。',
        out='一行 $n$ 个整数，表示最终数组，用空格隔开。',
        hint='对差分数组做 `d[l] += v; d[r+1] -= v`，最后求一次前缀和，复杂度和 $m$ 无关。',
        sample=('3 2\n1 2 3\n1 2 10\n2 3 -5', '11 7 -2'),
        gen=gen_diff,
        solve=solve_diff,
        brute=brute_diff)


# ------------------------------------------------------------------ 3
def gen_twosum(rnd):
    out = []
    for _ in range(4):
        n = rnd.randint(2, 12)
        a = sorted(rnd.sample(range(-20, 21), n))
        if rnd.random() < 0.5 and n >= 2:
            i, j = sorted(rnd.sample(range(n), 2))
            t = a[i] + a[j]
        else:
            t = rnd.randint(-40, 40)
        out.append('%d %d\n%s' % (n, t, ' '.join(map(str, a))))
    out.append('5 9\n1 2 3 4 5')
    return out


def solve_twosum(s):
    lines = s.strip().split('\n')
    n, t = map(int, lines[0].split())
    a = list(map(int, lines[1].split()))
    i, j = 0, n - 1
    while i < j:
        sm = a[i] + a[j]
        if sm == t:
            return '%d %d' % (i + 1, j + 1)
        if sm < t:
            i += 1
        else:
            j -= 1
    return 'No'


def brute_twosum(s):
    lines = s.strip().split('\n')
    n, t = map(int, lines[0].split())
    a = list(map(int, lines[1].split()))
    for i in range(n):
        for j in range(i + 1, n):
            if a[i] + a[j] == t:
                return '%d %d' % (i + 1, j + 1)
    return 'No'


problem(PROBLEMS,
        title='有序数组的两数之和',
        diff='普及/提高-',
        tags=['双指针', '二分', '枚举'],
        src='参考：LeetCode 167 两数之和 II',
        desc='给定一个**升序**数组和一个目标值 $t$，找出两个数，使它们的和等于 $t$。\n\n'
             '如果有多组解，输出下标字典序最小的一组（即 $i$ 尽量小）。下标从 1 开始。',
        inp='第一行两个整数 $n, t$（$2 \\le n \\le 10^5$，$|t| \\le 10^9$）。\n\n'
            '第二行 $n$ 个整数，**保证非降序**，绝对值不超过 $10^9$。',
        out='一行两个整数 $i, j$（$i < j$），表示一组解；无解输出 `No`。',
        hint='两个指针分别指向首尾：和太小就让左指针右移，和太大就让右指针左移，$O(n)$ 即可。',
        sample=('5 9\n1 2 3 4 5', '4 5'),
        gen=gen_twosum,
        solve=solve_twosum,
        brute=brute_twosum)


# ------------------------------------------------------------------ 4
def gen_minsub(rnd):
    out = []
    for _ in range(4):
        n = rnd.randint(1, 15)
        a = [rnd.randint(1, 20) for _ in range(n)]
        s = rnd.randint(1, sum(a) + 10)
        out.append('%d %d\n%s' % (n, s, ' '.join(map(str, a))))
    out.append('6 7\n2 3 1 2 4 3')
    return out


def solve_minsub(s):
    lines = s.strip().split('\n')
    n, target = map(int, lines[0].split())
    a = list(map(int, lines[1].split()))
    left = total = 0
    best = n + 1
    for right in range(n):
        total += a[right]
        while total >= target:
            best = min(best, right - left + 1)
            total -= a[left]
            left += 1
    return '0' if best > n else str(best)


def brute_minsub(s):
    lines = s.strip().split('\n')
    n, target = map(int, lines[0].split())
    a = list(map(int, lines[1].split()))
    best = 0
    for i in range(n):
        sm = 0
        for j in range(i, n):
            sm += a[j]
            if sm >= target:
                if best == 0 or j - i + 1 < best:
                    best = j - i + 1
                break
    return str(best)


problem(PROBLEMS,
        title='长度最小的子数组',
        diff='普及/提高-',
        tags=['双指针', '前缀和', '二分'],
        src='参考：LeetCode 209 长度最小的子数组',
        desc='给定一个正整数数组和一个目标值 $s$，找出和**大于等于** $s$ 的、长度最短的连续子数组，输出它的长度。\n\n'
             '如果不存在这样的子数组，输出 `0`。',
        inp='第一行两个正整数 $n, s$（$1 \\le n \\le 10^5$，$1 \\le s \\le 10^9$）。\n\n'
            '第二行 $n$ 个正整数（不超过 $10^4$）。',
        out='一个整数，表示最短长度；不存在输出 `0`。',
        hint='维护一个左右指针的窗口，窗口和达到 $s$ 就尝试收缩左边界，全程 $O(n)$。',
        sample=('6 7\n2 3 1 2 4 3', '2'),
        gen=gen_minsub,
        solve=solve_minsub,
        brute=brute_minsub)


# ------------------------------------------------------------------ 5
def gen_activity(rnd):
    out = []
    for _ in range(4):
        n = rnd.randint(1, 10)
        segs = []
        for _ in range(n):
            l = rnd.randint(0, 20)
            r = rnd.randint(l, 25)
            segs.append('%d %d' % (l, r))
        out.append('%d\n%s' % (n, '\n'.join(segs)))
    out.append('4\n1 3\n2 4\n3 5\n5 6')
    return out


def solve_activity(s):
    lines = s.strip().split('\n')
    n = int(lines[0])
    segs = sorted((tuple(map(int, ln.split())) for ln in lines[1:1 + n]), key=lambda x: (x[1], x[0]))
    cnt, last = 0, -10 ** 18
    for l, r in segs:
        if l >= last:
            cnt += 1
            last = r
    return str(cnt)


def brute_activity(s):
    lines = s.strip().split('\n')
    n = int(lines[0])
    segs = [tuple(map(int, ln.split())) for ln in lines[1:1 + n]]
    best = 0
    for mask in range(1 << n):
        chosen = [segs[i] for i in range(n) if mask >> i & 1]
        chosen.sort()
        ok = all(chosen[i][1] <= chosen[i + 1][0] for i in range(len(chosen) - 1))
        if ok:
            best = max(best, len(chosen))
    return str(best)


problem(PROBLEMS,
        title='活动选择',
        diff='普及/提高-',
        tags=['贪心', '排序'],
        src='经典贪心 · 洛谷 P1803 线段覆盖',
        desc='有 $n$ 个活动，每个活动占据一个时间区间 $[l, r]$。同一个人同一时间只能参加一个活动，'
             '但一个活动结束时可以立刻开始下一个（端点相接不算冲突）。\n\n'
             '问最多能参加多少个活动。',
        inp='第一行一个正整数 $n$（$1 \\le n \\le 10^5$）。\n\n'
            '接下来 $n$ 行，每行两个整数 $l, r$（$0 \\le l \\le r \\le 10^9$）。',
        out='一个整数，表示最多能参加的活动数。',
        hint='按结束时间从小到大排序，能参加就参加。这是区间调度的经典贪心策略。',
        sample=('4\n1 3\n2 4\n3 5\n5 6', '3'),
        gen=gen_activity,
        solve=solve_activity,
        brute=brute_activity)


# ------------------------------------------------------------------ 6
def gen_cover(rnd):
    out = []
    for _ in range(4):
        m = rnd.randint(2, 15)
        n = rnd.randint(1, 8)
        segs = []
        for _ in range(n):
            l = rnd.randint(1, max(1, m - 1))
            r = rnd.randint(l, m)
            segs.append('%d %d' % (l, r))
        out.append('%d %d\n%s' % (n, m, '\n'.join(segs)))
    out.append('3 10\n1 5\n4 8\n7 10')
    return out


def solve_cover(s):
    lines = s.strip().split('\n')
    n, m = map(int, lines[0].split())
    segs = sorted(tuple(map(int, ln.split())) for ln in lines[1:1 + n])
    cur, i, cnt = 1, 0, 0
    while cur <= m:
        far = -1
        while i < n and segs[i][0] <= cur:
            far = max(far, segs[i][1])
            i += 1
        if far < cur:
            return '-1'
        cnt += 1
        cur = far + 1
    return str(cnt)


problem(PROBLEMS,
        title='区间覆盖',
        diff='普及/提高-',
        tags=['贪心', '排序'],
        src='参考：洛谷 P1514 引水入城（简化）',
        desc='有一条线段，范围是 $[1, m]$。给定 $n$ 个闭区间，选出尽量少的区间，把整条线段完全覆盖。',
        inp='第一行两个正整数 $n, m$（$1 \\le n \\le 10^5$，$1 \\le m \\le 10^9$）。\n\n'
            '接下来 $n$ 行，每行两个整数 $l, r$（$1 \\le l \\le r \\le 10^9$）。',
        out='一个整数，表示最少需要的区间数；如果无法覆盖，输出 `-1`。',
        hint='按左端点排序。设当前已覆盖到 $cur$，在所有左端点 $\\le cur$ 的区间里挑右端点最远的那个。',
        sample=('3 10\n1 5\n4 8\n7 10', '3'),
        gen=gen_cover,
        solve=solve_cover)


# ------------------------------------------------------------------ 7
def gen_water(rnd):
    out = []
    for _ in range(4):
        n = rnd.randint(1, 8)
        out.append('%d\n%s' % (n, ' '.join(str(rnd.randint(1, 30)) for _ in range(n))))
    out.append('4\n3 1 4 2')
    return out


def solve_water(s):
    parts = s.split()
    n = int(parts[0])
    t = sorted(int(x) for x in parts[1:1 + n])
    total = sum(x * (n - 1 - i) for i, x in enumerate(t))
    return '%.2f' % (total / n)


def brute_water(s):
    parts = s.split()
    n = int(parts[0])
    t = sorted(int(x) for x in parts[1:1 + n])
    wait = 0
    cur = 0
    for x in t:
        wait += cur
        cur += x
    return '%.2f' % (wait / n)


problem(PROBLEMS,
        title='排队接水',
        diff='普及/提高-',
        tags=['贪心', '排序'],
        src='参考：洛谷 P1223 排队接水',
        desc='有 $n$ 个人排队接水，第 $i$ 个人接满水需要 $t_i$ 分钟。安排一个接水顺序，使所有人的**平均等待时间**最小。\n\n'
             '等待时间指从开始排队到轮到自己接水的时间（不含自己接水的时间）。',
        inp='第一行一个正整数 $n$（$1 \\le n \\le 10^5$）。\n\n'
            '第二行 $n$ 个正整数 $t_i$（$1 \\le t_i \\le 10^4$）。',
        out='一个实数，表示最小平均等待时间，**保留 2 位小数**。',
        hint='接水快的人先上，总等待时间最短。设排序后为 $t_1 \\le t_2 \\le \\cdots$，'
             '第 $i$ 个人的等待时间就是前 $i-1$ 个人的接水时间之和。',
        sample=('4\n3 1 4 2', '2.50'),
        gen=gen_water,
        solve=solve_water,
        brute=brute_water)


# ------------------------------------------------------------------ 8
def gen_kth(rnd):
    out = []
    for _ in range(4):
        n = rnd.randint(1, 20)
        a = [rnd.randint(-100, 100) for _ in range(n)]
        k = rnd.randint(1, n)
        out.append('%d %d\n%s' % (n, k, ' '.join(map(str, a))))
    out.append('5 2\n3 1 4 1 5')
    return out


def solve_kth(s):
    lines = s.strip().split('\n')
    n, k = map(int, lines[0].split())
    a = sorted(map(int, lines[1].split()), reverse=True)
    return str(a[k - 1])


problem(PROBLEMS,
        title='第 k 大的数',
        diff='普及/提高-',
        tags=['排序', '分治'],
        src='经典排序应用 · 洛谷 P1138 第 k 小整数',
        desc='给定 $n$ 个整数，输出其中第 $k$ 大的数（相同的数分别计数）。\n\n'
             '例如序列 `3 1 4 1 5` 中，第 2 大的数是 4。',
        inp='第一行两个正整数 $n, k$（$1 \\le k \\le n \\le 10^5$）。\n\n'
            '第二行 $n$ 个整数，绝对值不超过 $10^9$。',
        out='一个整数，表示第 $k$ 大的数。',
        hint='降序排序后取第 $k$ 个；数据量大时可以用 `heapq.nlargest` 或快速选择。',
        sample=('5 2\n3 1 4 1 5', '4'),
        gen=gen_kth,
        solve=solve_kth)


# ------------------------------------------------------------------ 9
def gen_rpn(rnd):
    out = ['3 4 + 2 *', '5 1 2 + 4 * + 3 -']
    for _ in range(3):
        def leaf():
            if rnd.random() < 0.35:
                b = rnd.randint(1, 9)
                k = rnd.randint(1, 9)
                return '%d %d /' % (b * k, b)      # 保证整除，值为 k
            return str(rnd.randint(1, 20))

        def expr(depth):
            if depth <= 0 or rnd.random() < 0.4:
                return leaf()
            a, b = expr(depth - 1), expr(depth - 1)
            return '%s %s %s' % (a, b, rnd.choice(['+', '-', '*']))
        out.append(expr(3))
    return out


def solve_rpn(s):
    st = []
    for tok in s.split():
        if tok in '+-*/':
            b = st.pop()
            a = st.pop()
            if tok == '+':
                st.append(a + b)
            elif tok == '-':
                st.append(a - b)
            elif tok == '*':
                st.append(a * b)
            else:
                st.append(abs(a) // abs(b) * (1 if a * b >= 0 else -1))
        else:
            st.append(int(tok))
    return str(st[-1])


problem(PROBLEMS,
        title='后缀表达式求值',
        diff='普及/提高-',
        tags=['栈', '字符串', '模拟'],
        src='经典栈应用 · 洛谷 P1449 后缀表达式',
        desc='后缀表达式（逆波兰表达式）把运算符写在两个操作数之后，例如 `3 4 + 2 *` 表示 $(3+4) \\times 2$。\n\n'
             '给定一个后缀表达式，求它的值。表达式中的除法都保证整除。',
        inp='一行字符串，由整数和 `+ - * /` 组成，用空格分隔，长度不超过 $10^5$。',
        out='一个整数，表示表达式的值。',
        hint='从左到右扫描：遇到数字就入栈，遇到运算符就弹出两个数计算，再把结果压回栈。'
             '注意先弹出的是右操作数。',
        sample=('3 4 + 2 *', '14'),
        gen=gen_rpn,
        solve=solve_rpn)


# ------------------------------------------------------------------ 10
def gen_winmax(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(1, 15)
        k = rnd.randint(1, n)
        out.append('%d %d\n%s' % (n, k, ' '.join(str(rnd.randint(-50, 50)) for _ in range(n))))
    n, k = 2000, 50
    out.append('%d %d\n%s' % (n, k, ' '.join(str(rnd.randint(-10 ** 4, 10 ** 4)) for _ in range(n))))
    out.append('8 3\n1 3 -1 -3 5 3 6 7')
    return out


def solve_winmax(s):
    from collections import deque
    lines = s.strip().split('\n')
    n, k = map(int, lines[0].split())
    a = list(map(int, lines[1].split()))
    dq = deque()
    res = []
    for i, x in enumerate(a):
        while dq and a[dq[-1]] <= x:
            dq.pop()
        dq.append(i)
        if dq[0] <= i - k:
            dq.popleft()
        if i >= k - 1:
            res.append(str(a[dq[0]]))
    return ' '.join(res)


def brute_winmax(s):
    lines = s.strip().split('\n')
    n, k = map(int, lines[0].split())
    a = list(map(int, lines[1].split()))
    return ' '.join(str(max(a[i:i + k])) for i in range(n - k + 1))


problem(PROBLEMS,
        title='滑动窗口最大值',
        diff='普及/提高-',
        tags=['队列', '双指针'],
        src='参考：洛谷 P1886 滑动窗口',
        desc='有一个长度为 $n$ 的数组和一个大小为 $k$ 的窗口。窗口从最左端开始，每次向右移动一个位置，'
             '直到右端到达数组末尾。输出每一步窗口中最大的数。',
        inp='第一行两个正整数 $n, k$（$1 \\le k \\le n \\le 10^5$）。\n\n'
            '第二行 $n$ 个整数，绝对值不超过 $10^4$。',
        out='一行 $n-k+1$ 个整数，表示每个窗口的最大值，用空格隔开。',
        hint='用单调递减的双端队列存下标：队首永远是当前窗口最大值，加入新元素时从队尾弹掉更小的。',
        sample=('8 3\n1 3 -1 -3 5 3 6 7', '3 3 5 5 6 7'),
        gen=gen_winmax,
        solve=solve_winmax,
        brute=brute_winmax)


# ------------------------------------------------------------------ 11
def gen_perm(rnd):
    out = ['3', '1']
    for _ in range(3):
        out.append(str(rnd.randint(2, 6)))
    return out


def solve_perm(s):
    n = int(s.strip())
    res = []
    used = [False] * (n + 1)
    cur = []

    def dfs():
        if len(cur) == n:
            res.append(' '.join(map(str, cur)))
            return
        for i in range(1, n + 1):
            if not used[i]:
                used[i] = True
                cur.append(i)
                dfs()
                cur.pop()
                used[i] = False
    dfs()
    return '\n'.join(res)


problem(PROBLEMS,
        title='全排列',
        diff='普及/提高-',
        tags=['递归', '搜索', '枚举'],
        src='经典回溯 · 洛谷 P1706 全排列问题',
        desc='给定 $n$，按字典序输出 $1 \\sim n$ 的所有排列，每个排列占一行，数字之间用一个空格隔开。',
        inp='一个正整数 $n$（$1 \\le n \\le 7$）。',
        out='共 $n!$ 行，按字典序排列。',
        hint='回溯模板：用一个 `used` 数组记录哪些数字已经选过，选满 $n$ 个就输出并返回。',
        sample=('3', '1 2 3\n1 3 2\n2 1 3\n2 3 1\n3 1 2\n3 2 1'),
        gen=gen_perm,
        solve=solve_perm)


# ------------------------------------------------------------------ 12
def gen_subset_sum(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(1, 12)
        a = [rnd.randint(1, 20) for _ in range(n)]
        t = rnd.randint(1, 60)
        out.append('%d %d\n%s' % (n, t, ' '.join(map(str, a))))
    out.append('5 10\n1 2 3 4 5')
    out.append('3 100\n1 2 3')
    return out


def solve_subset_sum(s):
    lines = s.strip().split('\n')
    n, t = map(int, lines[0].split())
    a = list(map(int, lines[1].split()))
    dp = [0] * (t + 1)
    dp[0] = 1
    for x in a:
        for j in range(t, x - 1, -1):
            dp[j] += dp[j - x]
    return str(dp[t])


def brute_subset_sum(s):
    lines = s.strip().split('\n')
    n, t = map(int, lines[0].split())
    a = list(map(int, lines[1].split()))
    cnt = 0
    for mask in range(1 << n):
        if sum(a[i] for i in range(n) if mask >> i & 1) == t:
            cnt += 1
    return str(cnt)


problem(PROBLEMS,
        title='子集和计数',
        diff='普及/提高-',
        tags=['动态规划', '枚举', '递归'],
        src='参考：洛谷 P1164 小 A 点菜',
        desc='给定 $n$ 个正整数和一个目标值 $t$，从这 $n$ 个数中选出若干个（每个数最多选一次），'
             '使它们的和恰好等于 $t$。求有多少种选法。\n\n'
             '两种选法不同，当且仅当选取的下标集合不同。',
        inp='第一行两个正整数 $n, t$（$1 \\le n \\le 30$，$1 \\le t \\le 2000$）。\n\n'
            '第二行 $n$ 个正整数（不超过 $100$）。',
        out='一个整数，表示方案数。',
        hint='0/1 背包计数：`dp[j] += dp[j - x]`，内层循环必须**倒序**，否则同一个数会被重复使用。',
        sample=('5 10\n1 2 3 4 5', '3'),
        gen=gen_subset_sum,
        solve=solve_subset_sum,
        brute=brute_subset_sum)


# ------------------------------------------------------------------ 13
def gen_maze(rnd):
    out = []
    for _ in range(4):
        n, m = rnd.randint(2, 8), rnd.randint(2, 8)
        g = [[0] * m for _ in range(n)]
        for i in range(n):
            for j in range(m):
                if rnd.random() < 0.25:
                    g[i][j] = 1
        g[0][0] = g[n - 1][m - 1] = 0
        out.append('%d %d\n%s' % (n, m, '\n'.join(''.join(map(str, row)) for row in g)))
    out.append('3 3\n000\n110\n000')
    return out


def solve_maze(s):
    from collections import deque
    lines = s.strip().split('\n')
    n, m = map(int, lines[0].split())
    g = [list(map(int, lines[1 + i].strip())) for i in range(n)]
    dist = [[-1] * m for _ in range(n)]
    dist[0][0] = 0
    q = deque([(0, 0)])
    while q:
        x, y = q.popleft()
        if x == n - 1 and y == m - 1:
            return str(dist[x][y])
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < n and 0 <= ny < m and g[nx][ny] == 0 and dist[nx][ny] < 0:
                dist[nx][ny] = dist[x][y] + 1
                q.append((nx, ny))
    return '-1'


problem(PROBLEMS,
        title='迷宫最短路',
        diff='普及/提高-',
        tags=['搜索', '队列', '图论'],
        src='经典 BFS · 洛谷 P1746 离开中山路',
        desc='有一个 $n \\times m$ 的迷宫，`0` 表示可以走，`1` 表示障碍。'
             '从左上角 $(1,1)$ 出发，每次可以上下左右走一格，求到右下角 $(n,m)$ 的最少步数。',
        inp='第一行两个正整数 $n, m$（$1 \\le n, m \\le 1000$）。\n\n'
            '接下来 $n$ 行，每行一个长度为 $m$ 的 01 串。起点和终点保证是 `0`。',
        out='一个整数，表示最少步数；无法到达输出 `-1`。',
        hint='BFS 第一次到达某个格子时的步数就是最短步数，用队列逐层扩展即可。',
        sample=('3 3\n000\n110\n000', '4'),
        gen=gen_maze,
        solve=solve_maze)


# ------------------------------------------------------------------ 14
def gen_island(rnd):
    out = []
    for _ in range(4):
        n, m = rnd.randint(1, 8), rnd.randint(1, 8)
        g = [[1 if rnd.random() < 0.35 else 0 for _ in range(m)] for _ in range(n)]
        out.append('%d %d\n%s' % (n, m, '\n'.join(''.join(map(str, row)) for row in g)))
    out.append('4 5\n11000\n11000\n00100\n00011')
    return out


def solve_island(s):
    lines = s.strip().split('\n')
    n, m = map(int, lines[0].split())
    g = [list(map(int, lines[1 + i].strip())) for i in range(n)]
    seen = [[False] * m for _ in range(n)]
    cnt = 0
    for i in range(n):
        for j in range(m):
            if g[i][j] == 1 and not seen[i][j]:
                cnt += 1
                st = [(i, j)]
                seen[i][j] = True
                while st:
                    x, y = st.pop()
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < n and 0 <= ny < m and g[nx][ny] == 1 and not seen[nx][ny]:
                            seen[nx][ny] = True
                            st.append((nx, ny))
    return str(cnt)


problem(PROBLEMS,
        title='岛屿数量',
        diff='普及/提高-',
        tags=['搜索', '图论'],
        src='参考：LeetCode 200 岛屿数量',
        desc='给定一个 $n \\times m$ 的 01 网格，`1` 表示陆地，`0` 表示海水。\n\n'
             '上下左右相连的陆地属于同一个岛屿（斜对角不算）。求岛屿的数量。',
        inp='第一行两个正整数 $n, m$（$1 \\le n, m \\le 500$）。\n\n'
            '接下来 $n$ 行，每行一个长度为 $m$ 的 01 串。',
        out='一个整数，表示岛屿数量。',
        hint='扫描每个格子，遇到未访问的陆地就用 DFS/BFS 把整个岛屿标记掉，计数加一。',
        sample=('4 5\n11000\n11000\n00100\n00011', '3'),
        gen=gen_island,
        solve=solve_island)


# ------------------------------------------------------------------ 15
def gen_union(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(2, 10)
        m = rnd.randint(1, 8)
        rel = []
        for _ in range(m):
            a, b = rnd.randint(1, n), rnd.randint(1, n)
            rel.append('%d %d' % (a, b))
        q = 5
        qs = ['%d %d' % (rnd.randint(1, n), rnd.randint(1, n)) for _ in range(q)]
        out.append('%d %d\n%s\n%d\n%s' % (n, m, '\n'.join(rel), q, '\n'.join(qs)))
    out.append('5 3\n1 2\n2 3\n4 5\n3\n1 3\n1 4\n4 5')
    out.append('2 1\n1 2\n2\n1 2\n1 1')
    return out


def solve_union(s):
    lines = s.strip().split('\n')
    n, m = map(int, lines[0].split())
    par = list(range(n + 1))

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x

    for ln in lines[1:1 + m]:
        a, b = map(int, ln.split())
        ra, rb = find(a), find(b)
        if ra != rb:
            par[ra] = rb
    q = int(lines[1 + m])
    res = []
    for ln in lines[2 + m:2 + m + q]:
        a, b = map(int, ln.split())
        res.append('Yes' if find(a) == find(b) else 'No')
    return '\n'.join(res)


problem(PROBLEMS,
        title='亲戚',
        diff='普及/提高-',
        tags=['并查集', '图论'],
        src='参考：洛谷 P1551 亲戚',
        desc='有 $n$ 个人，编号 $1 \\sim n$。已知 $m$ 对亲戚关系，亲戚关系具有传递性：'
             '如果 A 和 B 是亲戚、B 和 C 是亲戚，那么 A 和 C 也是亲戚。\n\n'
             '回答 $q$ 次询问：两个人是否是亲戚。',
        inp='第一行两个整数 $n, m$（$1 \\le n \\le 10^5$，$0 \\le m \\le 10^5$）。\n\n'
            '接下来 $m$ 行，每行两个整数 $a, b$，表示 $a$ 和 $b$ 是亲戚。\n\n'
            '接下来一行一个整数 $q$（$1 \\le q \\le 10^5$）。\n\n'
            '接下来 $q$ 行，每行两个整数，表示一次询问。',
        out='共 $q$ 行，是亲戚输出 `Yes`，否则输出 `No`。',
        hint='并查集：`find` 找根，`union` 合并两个集合。加上路径压缩后近似 $O(1)$。',
        sample=('5 3\n1 2\n2 3\n4 5\n3\n1 3\n1 4\n4 5', 'Yes\nNo\nYes'),
        gen=gen_union,
        solve=solve_union)


# ------------------------------------------------------------------ 16
def gen_topo(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(2, 8)
        m = rnd.randint(1, 10)
        edges = set()
        for _ in range(m):
            a = rnd.randint(1, n)
            b = rnd.randint(1, n)
            if a != b:
                edges.add((a, b))
        # 只保留不成环的边：a < b 一定无环
        edges = sorted((a, b) for a, b in edges if a < b)
        out.append('%d %d\n%s' % (n, len(edges), '\n'.join('%d %d' % e for e in edges)))
    out.append('4 3\n1 2\n2 3\n1 4')
    out.append('3 3\n1 2\n2 3\n3 1')
    return out


def solve_topo(s):
    lines = s.strip().split('\n')
    n, m = map(int, lines[0].split())
    adj = [[] for _ in range(n + 1)]
    indeg = [0] * (n + 1)
    for ln in lines[1:1 + m]:
        a, b = map(int, ln.split())
        adj[a].append(b)
        indeg[b] += 1
    heap = [i for i in range(1, n + 1) if indeg[i] == 0]
    heapq.heapify(heap)
    res = []
    while heap:
        u = heapq.heappop(heap)
        res.append(u)
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                heapq.heappush(heap, v)
    if len(res) != n:
        return 'No'
    return ' '.join(map(str, res))


problem(PROBLEMS,
        title='课程安排',
        diff='普及/提高-',
        tags=['图论', '队列', '排序'],
        src='参考：洛谷 P1113 杂务（拓扑排序）',
        desc='有 $n$ 门课程，编号 $1 \\sim n$，还有 $m$ 条先修关系：$a \\to b$ 表示学 $b$ 之前必须先学 $a$。\n\n'
             '请给出一个合法的学习顺序。如果存在循环依赖（无法学完所有课程），输出 `No`。\n\n'
             '为了答案唯一，要求输出**字典序最小**的合法顺序。',
        inp='第一行两个正整数 $n, m$（$1 \\le n \\le 10^5$，$0 \\le m \\le 2 \\times 10^5$）。\n\n'
            '接下来 $m$ 行，每行两个整数 $a, b$，表示 $a$ 是 $b$ 的先修课。',
        out='一行 $n$ 个整数，表示字典序最小的学习顺序；有环输出 `No`。',
        hint='拓扑排序时把入度为 0 的点放进**小根堆**而不是普通队列，就能保证字典序最小。',
        sample=('4 3\n1 2\n2 3\n1 4', '1 2 3 4'),
        gen=gen_topo,
        solve=solve_topo)


# ------------------------------------------------------------------ 17
def gen_nextbig(rnd):
    out = []
    for _ in range(4):
        n = rnd.randint(1, 12)
        out.append('%d\n%s' % (n, ' '.join(str(rnd.randint(-20, 20)) for _ in range(n))))
    out.append('5\n2 1 5 3 4')
    return out


def solve_nextbig(s):
    parts = s.split()
    n = int(parts[0])
    a = [int(x) for x in parts[1:1 + n]]
    res = [-1] * n
    st = []
    for i in range(n - 1, -1, -1):
        while st and a[st[-1]] <= a[i]:
            st.pop()
        res[i] = a[st[-1]] if st else -1
        st.append(i)
    return ' '.join(map(str, res))


def brute_nextbig(s):
    parts = s.split()
    n = int(parts[0])
    a = [int(x) for x in parts[1:1 + n]]
    res = []
    for i in range(n):
        v = -1
        for j in range(i + 1, n):
            if a[j] > a[i]:
                v = a[j]
                break
        res.append(str(v))
    return ' '.join(res)


problem(PROBLEMS,
        title='下一个更大元素',
        diff='普及/提高-',
        tags=['栈', '枚举'],
        src='参考：洛谷 P5788 单调栈',
        desc='给定一个数组，对每个位置 $i$，找出它右边**第一个**比 $a_i$ 大的数。如果不存在，输出 `-1`。',
        inp='第一行一个正整数 $n$（$1 \\le n \\le 10^5$）。\n\n'
            '第二行 $n$ 个整数（$|a_i| \\le 10^9$）。',
        out='一行 $n$ 个整数，用空格隔开。',
        hint='从右往左扫，维护一个单调递减的栈：栈顶就是右边第一个更大的数。整体 $O(n)$。',
        sample=('5\n2 1 5 3 4', '5 5 -1 4 -1'),
        gen=gen_nextbig,
        solve=solve_nextbig,
        brute=brute_nextbig)


# ------------------------------------------------------------------ 18
def gen_inv(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(1, 15)
        out.append('%d\n%s' % (n, ' '.join(str(rnd.randint(-20, 20)) for _ in range(n))))
    n = 3000
    out.append('%d\n%s' % (n, ' '.join(str(rnd.randint(1, 10 ** 6)) for _ in range(n))))
    out.append('4\n4 3 2 1')
    return out


def _merge_count(a):
    if len(a) <= 1:
        return a, 0
    mid = len(a) // 2
    left, cl = _merge_count(a[:mid])
    right, cr = _merge_count(a[mid:])
    merged, i, j, c = [], 0, 0, cl + cr
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
            c += len(left) - i
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged, c


def solve_inv(s):
    def merge_count(a):
        if len(a) <= 1:
            return a, 0
        mid = len(a) // 2
        left, cl = merge_count(a[:mid])
        right, cr = merge_count(a[mid:])
        merged, i, j, c = [], 0, 0, cl + cr
        while i < len(left) and j < len(right):
            if left[i] <= right[j]:
                merged.append(left[i])
                i += 1
            else:
                merged.append(right[j])
                j += 1
                c += len(left) - i
        merged.extend(left[i:])
        merged.extend(right[j:])
        return merged, c

    parts = s.split()
    n = int(parts[0])
    a = [int(x) for x in parts[1:1 + n]]
    return str(merge_count(a)[1])


def brute_inv(s):
    parts = s.split()
    n = int(parts[0])
    a = [int(x) for x in parts[1:1 + n]]
    return str(sum(1 for i in range(n) for j in range(i + 1, n) if a[i] > a[j]))


problem(PROBLEMS,
        title='逆序对',
        diff='普及/提高-',
        tags=['分治', '排序'],
        src='参考：洛谷 P1908 逆序对',
        desc='在一个序列中，如果 $i < j$ 且 $a_i > a_j$，就称 $(i, j)$ 是一对逆序对。求序列中逆序对的总数。',
        inp='第一行一个正整数 $n$（$1 \\le n \\le 10^5$）。\n\n'
            '第二行 $n$ 个整数（$|a_i| \\le 10^9$）。',
        out='一个整数，表示逆序对数量。',
        hint='归并排序合并两个有序段时，右段元素先出队就说明它比左段剩下的都小，一次性累加 `len(left) - i`。',
        sample=('4\n4 3 2 1', '6'),
        gen=gen_inv,
        solve=solve_inv,
        brute=brute_inv)


# ------------------------------------------------------------------ 19
def gen_pow(rnd):
    out = []
    for _ in range(4):
        out.append('%d %d %d' % (rnd.randint(1, 10 ** 9), rnd.randint(0, 10 ** 9), rnd.randint(1, 10 ** 9)))
    out.append('2 10 1000')
    return out


def solve_pow(s):
    a, b, p = map(int, s.split())
    return str(pow(a, b, p))


problem(PROBLEMS,
        title='快速幂',
        diff='普及/提高-',
        tags=['数学', '分治', '思维'],
        src='参考：洛谷 P1226 快速幂',
        desc='计算 $a^b \\bmod p$。由于 $b$ 可能很大，直接循环乘 $b$ 次会超时。',
        inp='一行三个整数 $a, b, p$（$1 \\le a, p \\le 10^9$，$0 \\le b \\le 10^9$）。',
        out='一个整数，表示 $a^b \\bmod p$。',
        hint='把指数按二进制拆分：$a^b = a^{b/2} \\times a^{b/2}$（$b$ 为偶数），每次把指数减半，$O(\\log b)$。',
        sample=('2 10 1000', '24'),
        gen=gen_pow,
        solve=solve_pow)


# ------------------------------------------------------------------ 20
def gen_rangeprime(rnd):
    out = []
    for _ in range(4):
        l = rnd.randint(1, 10 ** 6)
        r = l + rnd.randint(0, 5000)
        out.append('%d %d' % (l, r))
    out.append('1 100')
    return out


def solve_rangeprime(s):
    l, r = map(int, s.split())
    limit = int(r ** 0.5) + 1
    sieve = bytearray([1]) * (limit + 1)
    sieve[0] = sieve[1] = 0
    for i in range(2, int(limit ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i::i] = bytearray(len(sieve[i * i::i]))
    seg = bytearray([1]) * (r - l + 1)
    if l == 1:
        seg[0] = 0
    for p in range(2, limit + 1):
        if not sieve[p]:
            continue
        start = max(p * p, (l + p - 1) // p * p)
        for x in range(start, r + 1, p):
            seg[x - l] = 0
    return str(sum(seg))


def brute_rangeprime(s):
    l, r = map(int, s.split())
    if r > 200000:                 # 试除太慢，只在小区间上对拍
        return None
    cnt = 0
    for x in range(l, r + 1):
        if x < 2:
            continue
        ok = True
        d = 2
        while d * d <= x:
            if x % d == 0:
                ok = False
                break
            d += 1
        cnt += 1 if ok else 0
    return str(cnt)


problem(PROBLEMS,
        title='区间素数统计',
        diff='普及/提高-',
        tags=['数论', '数学', '枚举'],
        src='参考：洛谷 P1835 素数密度',
        desc='统计闭区间 $[L, R]$ 内素数的个数。区间长度不超过 $10^6$，但 $R$ 可能很大，'
             '不能直接开一个大小为 $R$ 的数组。',
        inp='一行两个正整数 $L, R$（$1 \\le L \\le R \\le 10^9$，$R - L \\le 10^6$）。',
        out='一个整数，表示区间内素数个数。',
        hint='先筛出 $\\sqrt{R}$ 以内的素数，再用这些素数去标记区间内的合数（区间筛）。',
        sample=('1 100', '25'),
        gen=gen_rangeprime,
        solve=solve_rangeprime,
        brute=brute_rangeprime)


# ------------------------------------------------------------------ 21
def gen_dutch(rnd):
    out = []
    for _ in range(4):
        n = rnd.randint(1, 20)
        out.append('%d\n%s' % (n, ' '.join(str(rnd.randint(0, 2)) for _ in range(n))))
    out.append('6\n2 0 1 2 1 0')
    return out


def solve_dutch(s):
    parts = s.split()
    n = int(parts[0])
    a = [int(x) for x in parts[1:1 + n]]
    cnt = [0, 0, 0]
    for x in a:
        cnt[x] += 1
    res = [0] * cnt[0] + [1] * cnt[1] + [2] * cnt[2]
    return ' '.join(map(str, res))


problem(PROBLEMS,
        title='荷兰国旗问题',
        diff='普及/提高-',
        tags=['排序', '双指针', '模拟'],
        src='经典三路划分 · LeetCode 75',
        desc='给定一个只包含 0、1、2 的数组，把它按 0、1、2 的顺序排好序后输出。\n\n'
             '计数排序当然可以；本题的经典做法是用三个指针一次扫描完成（荷兰国旗问题）。',
        inp='第一行一个正整数 $n$（$1 \\le n \\le 10^5$）。\n\n'
            '第二行 $n$ 个整数，每个都是 0、1 或 2。',
        out='一行 $n$ 个整数，表示排序后的数组。',
        hint='三个指针 `low, mid, high`：遇到 0 就和 `low` 交换，遇到 2 就和 `high` 交换，遇到 1 直接跳过。',
        sample=('6\n2 0 1 2 1 0', '0 0 1 1 2 2'),
        gen=gen_dutch,
        solve=solve_dutch)


# ------------------------------------------------------------------ 22
def gen_majority(rnd):
    out = []
    for _ in range(4):
        n = rnd.randint(1, 20)
        major = rnd.randint(1, 5)
        a = [major] * (n // 2 + 1) + [rnd.randint(6, 9) for _ in range(n - n // 2 - 1)]
        rnd.shuffle(a)
        out.append('%d\n%s' % (n, ' '.join(map(str, a))))
    out.append('7\n2 2 1 1 1 2 2')
    return out


def solve_majority(s):
    parts = s.split()
    n = int(parts[0])
    a = [int(x) for x in parts[1:1 + n]]
    cand, cnt = None, 0
    for x in a:
        if cnt == 0:
            cand, cnt = x, 1
        elif x == cand:
            cnt += 1
        else:
            cnt -= 1
    return str(cand)


def brute_majority(s):
    parts = s.split()
    n = int(parts[0])
    a = [int(x) for x in parts[1:1 + n]]
    for x in set(a):
        if a.count(x) * 2 > n:
            return str(x)
    return '-1'


problem(PROBLEMS,
        title='出现次数超过一半的数',
        diff='普及/提高-',
        tags=['思维', '哈希', '枚举'],
        src='经典摩尔投票 · LeetCode 169',
        desc='给定一个长度为 $n$ 的数组，其中有一个数出现的次数**严格超过** $n/2$。找出这个数。\n\n'
             '要求空间复杂度 $O(1)$：不能开哈希表统计每个数出现了多少次。',
        inp='第一行一个正整数 $n$（$1 \\le n \\le 10^5$）。\n\n'
            '第二行 $n$ 个整数，保证存在一个数出现次数超过 $n/2$。',
        out='一个整数，表示那个出现次数超过一半的数。',
        hint='摩尔投票：维护一个候选人和票数，相同则加票、不同则减票，票数为 0 时换候选人。最后剩下的就是答案。',
        sample=('7\n2 2 1 1 1 2 2', '2'),
        gen=gen_majority,
        solve=solve_majority,
        brute=brute_majority)
