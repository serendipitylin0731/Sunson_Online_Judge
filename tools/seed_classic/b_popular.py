# -*- coding: utf-8 -*-
"""普及- 26 题：字符串、排序、二分、递推、简单数论与大数。"""
import datetime
import math

from .spec import problem

PROBLEMS = []


# ------------------------------------------------------------------ 1
def gen_paldate(rnd):
    base = [20200202, 20111102, 19990909, 20211202]
    out = [str(x) for x in base[:2]]
    for _ in range(3):
        y = rnd.randint(1900, 2100)
        m = rnd.randint(1, 12)
        d = rnd.randint(1, 28)
        out.append('%04d%02d%02d' % (y, m, d))
    return out


def _valid_date(y, m, d):
    if not (1 <= m <= 12):
        return False
    days = [31, 29 if (y % 4 == 0 and y % 100 != 0) or y % 400 == 0 else 28,
            31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    return 1 <= d <= days[m - 1]


def solve_paldate(s):
    t = s.strip()
    y, m, d = int(t[:4]), int(t[4:6]), int(t[6:])
    days = [31, 29 if (y % 4 == 0 and y % 100 != 0) or y % 400 == 0 else 28,
            31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    if not (1 <= m <= 12) or not (1 <= d <= days[m - 1]):
        return 'No'
    return 'Yes' if t == t[::-1] else 'No'


def brute_paldate(s):
    t = s.strip()
    try:
        datetime.date(int(t[:4]), int(t[4:6]), int(t[6:]))
    except ValueError:
        return 'No'
    return 'Yes' if t == t[::-1] else 'No'


problem(PROBLEMS,
        title='回文日期',
        diff='普及-',
        tags=['字符串', '模拟', '数学'],
        src='参考：洛谷 P2010 回文日期',
        desc='一个 8 位数字表示的日期（形如 `YYYYMMDD`），如果把它倒过来读和原来完全一样，就叫「回文日期」。\n\n'
             '例如 `20200202` 倒过来还是 `20200202`，是回文日期；`20200101` 不是。\n\n'
             '给定一个 8 位数字，先判断它是不是一个合法日期，再判断它是不是回文日期。',
        inp='一行一个 8 位数字。',
        out='如果它既是合法日期又是回文日期，输出 `Yes`，否则输出 `No`。',
        hint='闰年 2 月有 29 天；月份要在 1~12 之间，日期不能超过当月天数。',
        sample=('20200202', 'Yes'),
        gen=gen_paldate,
        solve=solve_paldate,
        brute=brute_paldate)


# ------------------------------------------------------------------ 2
def gen_kthprime(rnd):
    return [str(rnd.randint(1, 5000)) for _ in range(3)] + ['1', '10000']


def solve_kthprime(s):
    k = int(s.strip())
    if k == 1:
        return '2'
    limit = 200000
    sieve = bytearray([1]) * limit
    sieve[0] = sieve[1] = 0
    for i in range(2, int(limit ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i::i] = bytearray(len(sieve[i * i::i]))
    cnt = 0
    for i in range(2, limit):
        if sieve[i]:
            cnt += 1
            if cnt == k:
                return str(i)
    return ''


problem(PROBLEMS,
        title='第 k 个素数',
        diff='普及-',
        tags=['数学', '数论', '枚举'],
        src='参考：洛谷 P3383 线性筛素数',
        desc='素数按从小到大排列：2, 3, 5, 7, 11, …。求第 $k$ 个素数。',
        inp='一个正整数 $k$（$1 \\le k \\le 10000$）。',
        out='一个整数，表示第 $k$ 个素数。',
        hint='第 10000 个素数是 104729。用埃氏筛预先求出 200000 以内的素数即可。',
        sample=('6', '13'),
        gen=gen_kthprime,
        solve=solve_kthprime)


# ------------------------------------------------------------------ 3
def gen_stairs(rnd):
    return [str(rnd.randint(1, 50)) for _ in range(3)] + ['1', '90']


def solve_stairs(s):
    n = int(s.strip())
    a, b = 1, 1
    for _ in range(n):
        a, b = b, a + b
    return str(a)


def brute_stairs(s):
    n = int(s.strip())
    from functools import lru_cache

    @lru_cache(None)
    def f(i):
        return 1 if i <= 1 else f(i - 1) + f(i - 2)
    return str(f(n))


problem(PROBLEMS,
        title='爬楼梯',
        diff='普及-',
        tags=['递推', '动态规划'],
        src='参考：LeetCode 70 爬楼梯',
        desc='楼梯共有 $n$ 级台阶。每次可以向上走 1 级或 2 级，问从地面走到第 $n$ 级共有多少种不同的走法。',
        inp='一个正整数 $n$（$1 \\le n \\le 90$）。',
        out='一个整数，表示走法总数。',
        hint='设 $f(i)$ 为走到第 $i$ 级的方案数，则 $f(i) = f(i-1) + f(i-2)$，'
             '初值 $f(0)=f(1)=1$。只保留最近两个值即可，空间 $O(1)$。',
        sample=('3', '3'),
        gen=gen_stairs,
        solve=solve_stairs,
        brute=brute_stairs)


# ------------------------------------------------------------------ 4
def gen_bin(rnd):
    return [str(rnd.randint(0, 10 ** 12)) for _ in range(3)] + ['0', '1000000000000000000']


def solve_bin(s):
    return bin(int(s.strip()))[2:]


problem(PROBLEMS,
        title='十进制转二进制',
        diff='普及-',
        tags=['数学', '模拟', '字符串'],
        src='经典进位制',
        desc='把一个十进制非负整数转换成二进制表示。',
        inp='一个非负整数 $n$（$0 \\le n \\le 10^{18}$）。',
        out='一行，表示 $n$ 的二进制形式，不要输出前导零（$n=0$ 时输出 `0`）。',
        hint='可以用「除 2 取余、倒序排列」手写，也可以直接用 `bin(n)[2:]`。',
        sample=('10', '1010'),
        gen=gen_bin,
        solve=solve_bin)


# ------------------------------------------------------------------ 5
def gen_base(rnd):
    out = []
    for _ in range(3):
        out.append('%d %d' % (rnd.randint(0, 10 ** 9), rnd.randint(2, 16)))
    out.append('255 16')
    out.append('0 2')
    return out


def solve_base(s):
    n, b = map(int, s.split())
    if n == 0:
        return '0'
    digits = '0123456789ABCDEF'
    r = []
    while n:
        r.append(digits[n % b])
        n //= b
    return ''.join(reversed(r))


problem(PROBLEMS,
        title='任意进制转换',
        diff='普及-',
        tags=['数学', '模拟', '字符串'],
        src='经典进位制',
        desc='把一个十进制非负整数转换成 $b$ 进制（$2 \\le b \\le 16$）。\n\n'
             '大于 9 的数字用大写字母表示：10 用 `A`，11 用 `B`，……，15 用 `F`。',
        inp='一行两个整数 $n$ 和 $b$（$0 \\le n \\le 10^9$，$2 \\le b \\le 16$）。',
        out='一行，表示 $n$ 的 $b$ 进制形式，不要输出前导零（$n=0$ 时输出 `0`）。',
        hint='准备一个 `"0123456789ABCDEF"` 字符串，不断取余数当索引，最后反转。',
        sample=('255 16', 'FF'),
        gen=gen_base,
        solve=solve_base)


# ------------------------------------------------------------------ 6
def gen_bracket(rnd):
    out = []
    out.append('([]{})')
    out.append('([)]')
    for _ in range(3):
        n = rnd.randint(1, 40)
        pool = '()[]{}'
        out.append(''.join(rnd.choice(pool) for _ in range(n)))
    return out


def solve_bracket(s):
    t = s.strip()
    pairs = {')': '(', ']': '[', '}': '{'}
    st = []
    for c in t:
        if c in '([{':
            st.append(c)
        else:
            if not st or st.pop() != pairs[c]:
                return 'No'
    return 'Yes' if not st else 'No'


problem(PROBLEMS,
        title='括号匹配',
        diff='普及-',
        tags=['字符串', '栈'],
        src='经典栈应用 · 洛谷 P1739',
        desc='给定一个只包含 `(`、`)`、`[`、`]`、`{`、`}` 的字符串，判断括号是否合法匹配。\n\n'
             '合法匹配要求：每个左括号都有同类型的右括号与之配对，且配对顺序不能交叉。',
        inp='一行字符串，长度不超过 $10^5$。',
        out='合法输出 `Yes`，否则输出 `No`。',
        hint='遇到左括号入栈，遇到右括号时检查栈顶是否为对应的左括号；最后栈必须为空。',
        sample=('([]{})', 'Yes'),
        gen=gen_bracket,
        solve=solve_bracket)


# ------------------------------------------------------------------ 7
def gen_dedup(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(1, 30)
        out.append('%d\n%s' % (n, ' '.join(str(rnd.randint(-50, 50)) for _ in range(n))))
    out.append('5\n1 1 1 1 1')
    out.append('3\n3 1 2')
    return out


def solve_dedup(s):
    parts = s.split()
    n = int(parts[0])
    arr = sorted(set(int(x) for x in parts[1:1 + n]))
    return '%d\n%s' % (len(arr), ' '.join(map(str, arr)))


problem(PROBLEMS,
        title='数组去重排序',
        diff='普及-',
        tags=['排序', '模拟'],
        src='参考：洛谷 P1059 明明的随机数',
        desc='给定 $n$ 个整数，去掉重复的数字，把剩下的数从小到大排序后输出。',
        inp='第一行一个正整数 $n$（$1 \\le n \\le 100$）。\n\n'
            '第二行 $n$ 个整数（$-100 \\le a_i \\le 100$），用空格隔开。',
        out='第一行输出不重复数字的个数。\n\n'
            '第二行按升序输出这些数字，用空格隔开。',
        hint='`sorted(set(a))` 一行完成去重和排序；也可以用桶排序。',
        sample=('6\n2 2 1 3 3 5', '4\n1 2 3 5'),
        gen=gen_dedup,
        solve=solve_dedup)


# ------------------------------------------------------------------ 8
def gen_binsearch(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(1, 30)
        a = sorted(rnd.randint(1, 30) for _ in range(n))
        qs = [rnd.choice(a + [rnd.randint(1, 30)]) for _ in range(5)]
        out.append('%d %d\n%s\n%s' % (n, len(qs), ' '.join(map(str, a)), ' '.join(map(str, qs))))
    out.append('5 3\n1 2 2 2 5\n2 3 1')
    out.append('1 2\n7\n7 8')
    return out


def solve_binsearch(s):
    lines = s.strip().split('\n')
    n, q = map(int, lines[0].split())
    a = list(map(int, lines[1].split()))
    res = []
    for x in map(int, lines[2].split()):
        lo, hi, pos = 0, n, -1
        while lo < hi:
            mid = (lo + hi) // 2
            if a[mid] >= x:
                hi = mid
            else:
                lo = mid + 1
        if lo < n and a[lo] == x:
            pos = lo + 1
        res.append(pos)
    return '\n'.join(map(str, res))


def brute_binsearch(s):
    lines = s.strip().split('\n')
    n, q = map(int, lines[0].split())
    a = list(map(int, lines[1].split()))
    res = []
    for x in map(int, lines[2].split()):
        res.append(a.index(x) + 1 if x in a else -1)
    return '\n'.join(map(str, res))


problem(PROBLEMS,
        title='二分查找（首次出现）',
        diff='普及-',
        tags=['二分', '排序'],
        src='参考：洛谷 P2249 查找',
        desc='给定一个升序排列的数组，回答若干次查询：数字 $x$ 第一次出现在哪个位置？\n\n'
             '如果用逐个比较的线性查找，最坏要扫完整个数组，请尝试用二分把每次查询降到 $O(\\log n)$。',
        inp='第一行两个正整数 $n, q$（$1 \\le n \\le 10^5$，$1 \\le q \\le 10^5$）。\n\n'
            '第二行 $n$ 个整数，非降序排列。\n\n'
            '第三行 $q$ 个整数，表示要查询的数字。',
        out='共 $q$ 行，每行一个整数，表示第一次出现的位置（从 1 开始）；不存在则输出 `-1`。',
        hint='找「第一个大于等于 x 的位置」，再判断该位置的数是否等于 x。',
        sample=('5 3\n1 2 2 2 5\n2 3 1', '2\n-1\n1'),
        gen=gen_binsearch,
        solve=solve_binsearch,
        brute=brute_binsearch)


# ------------------------------------------------------------------ 9
def gen_joseph(rnd):
    return ['%d %d' % (rnd.randint(1, 5000), rnd.randint(1, 30)) for _ in range(3)] + \
           ['5 3', '100000 7']


def solve_joseph(s):
    n, m = map(int, s.split())
    ans = 0
    for i in range(2, n + 1):
        ans = (ans + m) % i
    return str(ans + 1)


problem(PROBLEMS,
        title='约瑟夫环',
        diff='普及-',
        tags=['递推', '数学', '模拟'],
        src='参考：洛谷 P1996 约瑟夫问题',
        desc='$n$ 个人围成一圈，编号 $1 \\sim n$。从 1 号开始报数，报到 $m$ 的人出圈，'
             '下一个人重新从 1 开始报数，直到只剩一个人。求最后留下的人的编号。',
        inp='一行两个正整数 $n, m$（$1 \\le n \\le 10^5$，$1 \\le m \\le 1000$）。',
        out='一个整数，表示最后留下的人的编号。',
        hint='递推公式：$f(1)=0$，$f(i) = (f(i-1) + m) \\bmod i$，答案是 $f(n)+1$。倒着推比模拟快得多。',
        sample=('5 3', '4'),
        gen=gen_joseph,
        solve=solve_joseph)


# ------------------------------------------------------------------ 10
def gen_hanoi(rnd):
    return [str(rnd.randint(1, 30)) for _ in range(3)] + ['1', '64']


def solve_hanoi(s):
    return str(2 ** int(s.strip()) - 1)


problem(PROBLEMS,
        title='汉诺塔步数',
        diff='普及-',
        tags=['递推', '递归', '数学'],
        src='经典递归 · 汉诺塔',
        desc='有三根柱子，$n$ 个大小不同的圆盘按从大到小的顺序套在第一根柱子上。'
             '每次只能移动一个盘子，且大盘不能放在小盘上面。把所有盘子移到第三根柱子，最少需要多少步？',
        inp='一个正整数 $n$（$1 \\le n \\le 64$）。',
        out='一个整数，表示最少步数。',
        hint='设 $f(n)$ 为 $n$ 个盘子的步数，则 $f(n) = 2f(n-1) + 1$，解得 $f(n) = 2^n - 1$。',
        sample=('3', '7'),
        gen=gen_hanoi,
        solve=solve_hanoi)


# ------------------------------------------------------------------ 11
def gen_yanghui(rnd):
    return [str(rnd.randint(1, 15)) for _ in range(3)] + ['1', '20']


def solve_yanghui(s):
    n = int(s.strip())
    rows = []
    cur = [1]
    for i in range(n):
        rows.append(' '.join(map(str, cur)))
        cur = [1] + [cur[j] + cur[j + 1] for j in range(len(cur) - 1)] + [1]
    return '\n'.join(rows)


problem(PROBLEMS,
        title='杨辉三角',
        diff='普及-',
        tags=['递推', '数学', '模拟'],
        src='经典递推 · 杨辉三角',
        desc='输出杨辉三角的前 $n$ 行。\n\n'
             '杨辉三角的每一行首尾都是 1，中间每个数等于它上方两个数之和。',
        inp='一个正整数 $n$（$1 \\le n \\le 20$）。',
        out='共 $n$ 行，第 $i$ 行有 $i$ 个整数，用空格隔开，行末不要多输出空格。',
        hint='用上一行推出下一行：`[1] + [a[j]+a[j+1] ...] + [1]`。',
        sample=('4', '1\n1 1\n1 2 1\n1 3 3 1'),
        gen=gen_yanghui,
        solve=solve_yanghui)


# ------------------------------------------------------------------ 12
def gen_transpose(rnd):
    out = []
    for _ in range(3):
        n, m = rnd.randint(1, 5), rnd.randint(1, 5)
        rows = [str(n) + ' ' + str(m)]
        for _ in range(n):
            rows.append(' '.join(str(rnd.randint(0, 99)) for _ in range(m)))
        out.append('\n'.join(rows))
    out.append('2 3\n1 2 3\n4 5 6')
    out.append('1 1\n7')
    return out


def solve_transpose(s):
    lines = s.strip().split('\n')
    n, m = map(int, lines[0].split())
    g = [list(map(int, lines[i + 1].split())) for i in range(n)]
    res = [' '.join(str(g[i][j]) for i in range(n)) for j in range(m)]
    return '%d %d\n' % (m, n) + '\n'.join(res)


problem(PROBLEMS,
        title='矩阵转置',
        diff='普及-',
        tags=['模拟'],
        src='经典二维数组',
        desc='给定一个 $n$ 行 $m$ 列的矩阵，输出它的转置（把行和列互换）。',
        inp='第一行两个正整数 $n, m$（$1 \\le n, m \\le 100$）。\n\n'
            '接下来 $n$ 行，每行 $m$ 个整数，表示矩阵元素。',
        out='第一行输出 $m$ 和 $n$，用空格隔开。\n\n'
            '接下来 $m$ 行，每行 $n$ 个整数，表示转置后的矩阵。',
        hint='转置后第 $j$ 行第 $i$ 列的元素，就是原矩阵第 $i$ 行第 $j$ 列的元素。',
        sample=('2 3\n1 2 3\n4 5 6', '3 2\n1 4\n2 5\n3 6'),
        gen=gen_transpose,
        solve=solve_transpose)


# ------------------------------------------------------------------ 13
def gen_spiral(rnd):
    return [str(rnd.randint(1, 12)) for _ in range(3)] + ['1', '20']


def solve_spiral(s):
    n = int(s.strip())
    g = [[0] * n for _ in range(n)]
    top, bottom, left, right = 0, n - 1, 0, n - 1
    v = 1
    while top <= bottom and left <= right:
        for j in range(left, right + 1):
            g[top][j] = v
            v += 1
        top += 1
        for i in range(top, bottom + 1):
            g[i][right] = v
            v += 1
        right -= 1
        if top <= bottom:
            for j in range(right, left - 1, -1):
                g[bottom][j] = v
                v += 1
            bottom -= 1
        if left <= right:
            for i in range(bottom, top - 1, -1):
                g[i][left] = v
                v += 1
            left += 1
    return '\n'.join(' '.join(map(str, row)) for row in g)


problem(PROBLEMS,
        title='螺旋矩阵',
        diff='普及-',
        tags=['模拟'],
        src='参考：洛谷 P2239 螺旋矩阵',
        desc='把 $1 \\sim n^2$ 这些数字按顺时针螺旋的顺序填入一个 $n \\times n$ 的方阵。\n\n'
             '填法是：从左上角出发向右走，碰到边界或已填格就右转，直到填满整个方阵。',
        inp='一个正整数 $n$（$1 \\le n \\le 20$）。',
        out='共 $n$ 行，每行 $n$ 个整数，用空格隔开。',
        hint='维护上下左右四个边界，每填完一条边就收缩对应边界。',
        sample=('3', '1 2 3\n8 9 4\n7 6 5'),
        gen=gen_spiral,
        solve=solve_spiral)


# ------------------------------------------------------------------ 14
def gen_snake(rnd):
    return [str(rnd.randint(1, 12)) for _ in range(3)] + ['1', '15']


def solve_snake(s):
    n = int(s.strip())
    g, v = [], 1
    for i in range(n):
        row = list(range(v, v + n))
        v += n
        if i % 2 == 1:
            row.reverse()
        g.append(row)
    return '\n'.join(' '.join(map(str, r)) for r in g)


problem(PROBLEMS,
        title='蛇形填数',
        diff='普及-',
        tags=['模拟'],
        src='经典二维数组',
        desc='把 $1 \\sim n^2$ 依次填入 $n \\times n$ 的方阵：第一行从左到右，第二行从右到左，'
             '第三行从左到右……像蛇一样来回走。',
        inp='一个正整数 $n$（$1 \\le n \\le 15$）。',
        out='共 $n$ 行，每行 $n$ 个整数，用空格隔开。',
        hint='给每一行先生成连续的数，如果是偶数行（从 0 开始计数）就反转。',
        sample=('3', '1 2 3\n6 5 4\n7 8 9'),
        gen=gen_snake,
        solve=solve_snake)


# ------------------------------------------------------------------ 15
def gen_topchar(rnd):
    out = []
    for _ in range(3):
        pool = 'aabbcde'
        out.append(''.join(rnd.choice(pool) for _ in range(rnd.randint(1, 30))))
    out.append('aabbbcc')
    out.append('zzyyxx')
    return out


def solve_topchar(s):
    t = s.strip()
    cnt = {}
    for c in t:
        if c != ' ':
            cnt[c] = cnt.get(c, 0) + 1
    best = max(cnt.values())
    ch = min(k for k, v in cnt.items() if v == best)
    return '%s %d' % (ch, best)


problem(PROBLEMS,
        title='出现最多的字符',
        diff='普及-',
        tags=['字符串', '哈希', '模拟'],
        src='经典字符串统计',
        desc='统计一行字符串（不含空格）中每个字符出现的次数，输出出现次数最多的字符及其次数。\n\n'
             '如果有多个字符并列最多，输出 ASCII 码最小的那一个。',
        inp='一行非空字符串，只包含大小写字母和数字，长度不超过 $10^5$。',
        out='一行，一个字符和一个整数，用空格隔开。',
        hint='用字典计数，再找出最大值；并列时比较字符本身（字典序等价于 ASCII 顺序）。',
        sample=('aabbbcc', 'b 3'),
        gen=gen_topchar,
        solve=solve_topchar)


# ------------------------------------------------------------------ 16
def gen_compress(rnd):
    out = []
    for _ in range(3):
        pool = 'aabbccd'
        out.append(''.join(rnd.choice(pool) for _ in range(rnd.randint(1, 30))))
    out.append('aabbbcc')
    out.append('abc')
    return out


def solve_compress(s):
    t = s.strip()
    res = []
    i = 0
    while i < len(t):
        j = i
        while j < len(t) and t[j] == t[i]:
            j += 1
        res.append(t[i] + (str(j - i) if j - i > 1 else ''))
        i = j
    return ''.join(res)


problem(PROBLEMS,
        title='字符串压缩',
        diff='普及-',
        tags=['字符串', '模拟', '双指针'],
        src='经典字符串 · 游程编码',
        desc='把连续重复的字符改写成「字符 + 重复次数」的形式。\n\n'
             '只出现一次的字符不写次数。例如 `aabbbcc` 压缩成 `a2b3c2`，`abc` 压缩后仍是 `abc`。',
        inp='一行非空字符串，只包含小写字母，长度不超过 $10^5$。',
        out='一行，表示压缩后的字符串。',
        hint='用双指针 $i, j$ 找出每一段相同字符的区间，再拼上字符和长度。',
        sample=('aabbbcc', 'a2b3c2'),
        gen=gen_compress,
        solve=solve_compress)


# ------------------------------------------------------------------ 17
def gen_factor(rnd):
    return [str(rnd.randint(2, 10 ** 6)) for _ in range(3)] + ['2', '1000000000']


def solve_factor(s):
    n = int(s.strip())
    m = n
    fs = []
    d = 2
    while d * d <= n:
        while n % d == 0:
            fs.append(d)
            n //= d
        d += 1 if d == 2 else 2
    if n > 1:
        fs.append(n)
    return '%d=%s' % (m, '*'.join(map(str, fs)))


def brute_factor(s):
    n = int(s.strip())
    fs, d = [], 2
    while d * d <= n:
        while n % d == 0:
            fs.append(d)
            n //= d
        d += 1
    if n > 1:
        fs.append(n)
    return '%d=%s' % (int(s.strip()), '*'.join(map(str, fs)))


problem(PROBLEMS,
        title='质因数分解',
        diff='普及-',
        tags=['数学', '数论', '枚举'],
        src='参考：洛谷 P1075 质因数分解',
        desc='把一个正整数分解成质因数的乘积，按从小到大的顺序输出。',
        inp='一个整数 $n$（$2 \\le n \\le 10^9$）。',
        out='一行，格式为 `n=p1*p2*...*pk`，例如 `12=2*2*3`。',
        hint='从 2 开始试除，除到 $\\sqrt{n}$ 即可；如果最后剩下的数大于 1，它本身就是一个质因数。',
        sample=('12', '12=2*2*3'),
        gen=gen_factor,
        solve=solve_factor,
        brute=brute_factor)


# ------------------------------------------------------------------ 18
def gen_perfect(rnd):
    return [str(rnd.randint(1, 1000)) for _ in range(3)] + ['10000', '1']


def solve_perfect(s):
    n = int(s.strip())
    res = []
    for x in range(2, n + 1):
        sm = 1
        d = 2
        while d * d <= x:
            if x % d == 0:
                sm += d
                if d != x // d:
                    sm += x // d
            d += 1
        if sm == x:
            res.append(x)
    return '\n'.join(map(str, res)) if res else 'None'


problem(PROBLEMS,
        title='完全数',
        diff='普及-',
        tags=['数学', '枚举', '数论'],
        src='经典数论 · 完全数',
        desc='如果一个数恰好等于它所有真因子（不含自身的因子）之和，就称它为完全数。\n\n'
             '例如 $6 = 1+2+3$，$28 = 1+2+4+7+14$。输出 $n$ 以内的所有完全数。',
        inp='一个正整数 $n$（$1 \\le n \\le 10000$）。',
        out='每行一个完全数，从小到大排列。如果 $n$ 以内没有完全数，输出 `None`。',
        hint='枚举因子只需要到 $\\sqrt{x}$，成对的因子一起加；注意完全平方数不要重复加。',
        sample=('30', '6\n28'),
        gen=gen_perfect,
        solve=solve_perfect)


# ------------------------------------------------------------------ 19
def gen_datediff(rnd):
    out = ['2020-01-01\n2020-01-01', '2020-02-28\n2020-03-01']
    for _ in range(2):
        a = datetime.date(2000, 1, 1) + datetime.timedelta(days=rnd.randint(0, 8000))
        b = a + datetime.timedelta(days=rnd.randint(0, 2000))
        out.append('%s\n%s' % (a.isoformat(), b.isoformat()))
    out.append('1999-12-31\n2000-01-01')
    return out


def solve_datediff(s):
    import datetime
    lines = s.strip().split('\n')
    d1 = datetime.date(*map(int, lines[0].split('-')))
    d2 = datetime.date(*map(int, lines[1].split('-')))
    return str(abs((d2 - d1).days))


problem(PROBLEMS,
        title='两个日期相差多少天',
        diff='普及-',
        tags=['模拟', '数学'],
        src='经典日期计算 · 洛谷 P1157 同源',
        desc='给定两个合法的日期，求它们之间相差多少天（同一天相差 0 天）。',
        inp='两行，每行一个日期，格式为 `YYYY-MM-DD`（年份在 1900 ~ 2100 之间）。',
        out='一个整数，表示相差的天数（取绝对值）。',
        hint='Python 的 `datetime.date` 相减会得到一个 `timedelta`，取 `.days` 即可。',
        sample=('2020-02-28\n2020-03-01', '2'),
        gen=gen_datediff,
        solve=solve_datediff)


# ------------------------------------------------------------------ 20
def gen_bigadd(rnd):
    out = []
    for _ in range(3):
        a = str(rnd.randint(1, 10 ** 30))
        b = str(rnd.randint(1, 10 ** 30))
        out.append('%s\n%s' % (a, b))
    out.append('0\n0')
    out.append('9' * 500 + '\n1')
    return out


def solve_bigadd(s):
    a, b = s.strip().split('\n')
    return str(int(a) + int(b))


problem(PROBLEMS,
        title='大数相加',
        diff='普及-',
        tags=['高精度', '字符串', '模拟'],
        src='经典高精度 · 洛谷 P1601',
        desc='计算两个非负整数之和。这两个数可能非常长，超出 64 位整数范围。\n\n'
             'Python 的大整数可以直接相加，但建议你也试一试「竖式加法」的手写实现。',
        inp='两行，每行一个非负整数，位数不超过 1000，可能有前导零。',
        out='一行，表示两数之和，不要输出前导零。',
        hint='`int()` 能直接处理上千位的整数；手写则从低位向高位逐位相加并处理进位。',
        sample=('123\n456', '579'),
        gen=gen_bigadd,
        solve=solve_bigadd)


# ------------------------------------------------------------------ 21
def gen_bigfact(rnd):
    return [str(rnd.randint(1, 200)) for _ in range(3)] + ['500', '1']


def solve_bigfact(s):
    n = int(s.strip())
    r = 1
    for i in range(2, n + 1):
        r *= i
    return str(r)


def brute_bigfact(s):
    return str(math.factorial(int(s.strip())))


problem(PROBLEMS,
        title='大数阶乘',
        diff='普及-',
        tags=['高精度', '数学', '模拟'],
        src='经典高精度 · 洛谷 P1005 同源',
        desc='计算 $n!$ 的精确值。当 $n$ 较大时结果会非常长，需要高精度运算。',
        inp='一个正整数 $n$（$1 \\le n \\le 500$）。',
        out='一行，表示 $n!$ 的精确值。',
        hint='Python 的整数自带高精度，直接循环相乘即可；注意 `math.factorial` 也可以。',
        sample=('10', '3628800'),
        gen=gen_bigfact,
        solve=solve_bigfact,
        brute=brute_bigfact)


# ------------------------------------------------------------------ 22
def gen_matmul(rnd):
    out = []
    for _ in range(3):
        n, m, p = rnd.randint(1, 5), rnd.randint(1, 5), rnd.randint(1, 5)
        rows = ['%d %d %d' % (n, m, p)]
        for _ in range(n):
            rows.append(' '.join(str(rnd.randint(-9, 9)) for _ in range(m)))
        for _ in range(m):
            rows.append(' '.join(str(rnd.randint(-9, 9)) for _ in range(p)))
        out.append('\n'.join(rows))
    out.append('2 2 2\n1 2\n3 4\n5 6\n7 8')
    out.append('1 3 1\n1 2 3\n4\n5\n6')
    return out


def solve_matmul(s):
    lines = s.strip().split('\n')
    n, m, p = map(int, lines[0].split())
    a = [list(map(int, lines[1 + i].split())) for i in range(n)]
    b = [list(map(int, lines[1 + n + i].split())) for i in range(m)]
    c = [[sum(a[i][k] * b[k][j] for k in range(m)) for j in range(p)] for i in range(n)]
    return '\n'.join(' '.join(map(str, row)) for row in c)


problem(PROBLEMS,
        title='矩阵乘法',
        diff='普及-',
        tags=['模拟', '数学'],
        src='经典二维数组',
        desc='给定一个 $n \\times m$ 的矩阵 $A$ 和一个 $m \\times p$ 的矩阵 $B$，求它们的乘积 $C = A \\times B$。\n\n'
             '其中 $C_{ij} = \\sum_{k=1}^{m} A_{ik} \\times B_{kj}$。',
        inp='第一行三个正整数 $n, m, p$（$1 \\le n, m, p \\le 50$）。\n\n'
            '接下来 $n$ 行，每行 $m$ 个整数，表示 $A$。\n\n'
            '接下来 $m$ 行，每行 $p$ 个整数，表示 $B$。',
        out='共 $n$ 行，每行 $p$ 个整数，表示乘积矩阵 $C$。',
        hint='三层循环：枚举行 $i$、列 $j$、中间维度 $k$，累加 `a[i][k] * b[k][j]`。',
        sample=('2 2 2\n1 2\n3 4\n5 6\n7 8', '19 22\n43 50'),
        gen=gen_matmul,
        solve=solve_matmul)


# ------------------------------------------------------------------ 23
def gen_maxsub(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(1, 50)
        out.append('%d\n%s' % (n, ' '.join(str(rnd.randint(-100, 100)) for _ in range(n))))
    out.append('8\n-2 1 -3 4 -1 2 1 -5')
    out.append('3\n-1 -2 -3')
    return out


def solve_maxsub(s):
    parts = s.split()
    n = int(parts[0])
    a = [int(x) for x in parts[1:1 + n]]
    best = cur = a[0]
    for x in a[1:]:
        cur = max(x, cur + x)
        best = max(best, cur)
    return str(best)


def brute_maxsub(s):
    parts = s.split()
    n = int(parts[0])
    a = [int(x) for x in parts[1:1 + n]]
    best = None
    for i in range(n):
        sm = 0
        for j in range(i, n):
            sm += a[j]
            best = sm if best is None else max(best, sm)
    return str(best)


problem(PROBLEMS,
        title='最大子段和',
        diff='普及-',
        tags=['动态规划', '贪心', '枚举'],
        src='参考：洛谷 P1115 最大子段和',
        desc='给定一个长度为 $n$ 的整数序列，选出一段**连续**的子序列，使它们的和最大。\n\n'
             '子段不能为空，至少包含一个数。',
        inp='第一行一个正整数 $n$（$1 \\le n \\le 10^5$）。\n\n'
            '第二行 $n$ 个整数（$-10^4 \\le a_i \\le 10^4$），用空格隔开。',
        out='一个整数，表示最大子段和。',
        hint='设 $cur$ 为「以当前数结尾的最大和」，则 `cur = max(x, cur + x)`，'
             '一路取最大值即可，时间 $O(n)$。',
        sample=('8\n-2 1 -3 4 -1 2 1 -5', '6'),
        gen=gen_maxsub,
        solve=solve_maxsub,
        brute=brute_maxsub)


# ------------------------------------------------------------------ 24
def gen_dualpal(rnd):
    return [str(rnd.randint(1, 10000)) for _ in range(3)] + ['1000000', '10']


def solve_dualpal(s):
    n = int(s.strip())
    res = [x for x in range(1, n + 1)
           if str(x) == str(x)[::-1] and bin(x)[2:] == bin(x)[2:][::-1]]
    return '\n'.join(map(str, res)) if res else 'None'


problem(PROBLEMS,
        title='双进制回文数',
        diff='普及-',
        tags=['枚举', '字符串', '数学'],
        src='参考：洛谷 P1205 双基回文数',
        desc='如果一个数在十进制和二进制下都是回文数，就称它为「双进制回文数」。\n\n'
             '例如 5 的十进制是 `5`，二进制是 `101`，两者都是回文，所以 5 是双进制回文数。\n\n'
             '输出 $1 \\sim n$ 之间所有的双进制回文数。',
        inp='一个正整数 $n$（$1 \\le n \\le 10^6$）。',
        out='每行一个双进制回文数，从小到大排列；如果一个都没有，输出 `None`。',
        hint='用 `str(x)[::-1]` 判断十进制回文，用 `bin(x)[2:]` 判断二进制回文。',
        sample=('10', '1\n3\n5\n7\n9'),
        gen=gen_dualpal,
        solve=solve_dualpal)


# ------------------------------------------------------------------ 25
def gen_isbn(rnd):
    out = []
    for i in range(3):
        d = [rnd.randint(0, 9) for _ in range(9)]
        s = sum((i + 1) * d[i] for i in range(9)) % 11
        d.append(s)
        text = ''.join('X' if x == 10 else str(x) for x in d)
        if i == 0:
            out.append(text)                       # 正确
        elif i == 1:
            out.append(text[:9] + ('0' if text[9] != '0' else '1'))   # 校验位错
        else:
            out.append(text[:8] + str((int(text[8]) + 1) % 10) + text[9])  # 正文被改
    out.append('7302956789')
    out.append('730295678X')
    return out


def solve_isbn(s):
    t = s.strip().upper()
    total = sum((i + 1) * (10 if t[i] == 'X' else int(t[i])) for i in range(9))
    chk = total % 11
    want = 'X' if chk == 10 else str(chk)
    if t[9] == want:
        return 'Right'
    return t[:9] + want


problem(PROBLEMS,
        title='ISBN 号码校验',
        diff='普及-',
        tags=['字符串', '模拟', '数学'],
        src='参考：NOIP 2013 普及组  ISBN 号码',
        desc='ISBN-10 由 10 位字符组成，最后一位是校验码。\n\n'
             '校验规则：前 9 位数字分别乘以 1, 2, …, 9 后求和，把和除以 11 的余数作为校验码；'
             '余数为 10 时用 `X` 表示。\n\n'
             '给定一个 10 位字符串，判断校验码是否正确；不正确则输出修正后的号码。',
        inp='一行一个长度为 10 的字符串，前 9 位是数字，最后一位是数字或 `X`。',
        out='校验码正确输出 `Right`，否则输出修正校验码后的 10 位字符串。',
        hint='注意 `X` 代表 10；取余运算 `% 11` 的结果范围是 0~10。',
        sample=('7302956782', 'Right'),
        gen=gen_isbn,
        solve=solve_isbn)


# ------------------------------------------------------------------ 26
def gen_idcard(rnd):
    out = []
    for _ in range(4):
        body = ''.join(str(rnd.randint(0, 9)) for _ in range(17))
        out.append(body + _id_check(body))
    out.append('11010519491231002X')
    return out


_W = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
_M = '10X98765432'


def _id_check(body):
    return _M[sum(int(body[i]) * _W[i] for i in range(17)) % 11]


def solve_idcard(s):
    t = s.strip().upper()
    W = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
    M = '10X98765432'
    want = M[sum(int(t[i]) * W[i] for i in range(17)) % 11]
    return 'Right' if t[17] == want else t[:17] + want


problem(PROBLEMS,
        title='身份证校验码',
        diff='普及-',
        tags=['字符串', '模拟', '数学'],
        src='经典校验位 · 国标 GB 11643',
        desc='18 位身份证号的最后一位是校验码。\n\n'
             '计算方法：前 17 位分别乘以权重 `7 9 10 5 8 4 2 1 6 3 7 9 10 5 8 4 2`，求和后对 11 取余，'
             '余数 0~10 依次对应校验码 `1 0 X 9 8 7 6 5 4 3 2`。\n\n'
             '给定一个 18 位身份证号，判断校验码是否正确。',
        inp='一行一个 18 位字符串，前 17 位是数字，最后一位是数字或 `X`。',
        out='校验码正确输出 `Right`，否则输出修正后的 18 位号码（最后一位大写）。',
        hint='把权重表和映射表写成列表，用 `zip` 或下标循环求和即可。',
        sample=('11010519491231002X', 'Right'),
        gen=gen_idcard,
        solve=solve_idcard)
