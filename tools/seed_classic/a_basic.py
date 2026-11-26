# -*- coding: utf-8 -*-
"""入门 24 题：输入输出、分支、循环、字符串与数组的基本功。"""
import math

from .spec import problem

PROBLEMS = []


# ------------------------------------------------------------------ 1
def gen_rect(rnd):
    return ['%d %d' % (rnd.randint(1, 999), rnd.randint(1, 999)) for _ in range(3)] + \
           ['1 1', '1000 1000']


def solve_rect(s):
    a, b = map(int, s.split())
    return '%d\n%d' % (a * b, 2 * (a + b))


problem(PROBLEMS,
        title='矩形的面积与周长',
        diff='入门',
        tags=['模拟', '数学'],
        src='经典入门 · 顺序结构',
        desc='给定一个矩形的长和宽，求它的面积与周长。',
        inp='一行两个正整数 $a, b$（$1 \\le a, b \\le 1000$），表示矩形的长和宽。',
        out='第一行输出面积，第二行输出周长。',
        hint='面积 $= a \\times b$，周长 $= 2(a+b)$。注意输出两行。',
        sample=('3 5', '15\n16'),
        gen=gen_rect,
        solve=solve_rect)


# ------------------------------------------------------------------ 2
def gen_temp(rnd):
    return [str(rnd.randint(-40, 100)) for _ in range(3)] + ['-40', '100']


def solve_temp(s):
    c = int(s.strip())
    return '%.1f' % (c * 9 / 5 + 32)


def brute_temp(s):
    c = int(s.strip())
    # 用整数运算再拼字符串，避免浮点误差与负数整除的坑
    v10 = c * 18 + 320          # (c*9/5+32)*10
    sign = '-' if v10 < 0 else ''
    v = abs(v10)
    return '%s%d.%d' % (sign, v // 10, v % 10)


problem(PROBLEMS,
        title='摄氏温度转华氏温度',
        diff='入门',
        tags=['模拟', '数学'],
        src='经典入门 · 顺序结构',
        desc='摄氏温度 $C$ 与华氏温度 $F$ 的换算关系为 $F = C \\times 9 / 5 + 32$。\n\n'
             '给定摄氏温度，输出对应的华氏温度。',
        inp='一个整数 $C$（$-100 \\le C \\le 100$）。',
        out='一个实数，表示华氏温度，**保留 1 位小数**。',
        hint='`print("%.1f" % f)` 可以直接控制小数位数。',
        sample=('25', '77.0'),
        gen=gen_temp,
        solve=solve_temp,
        brute=brute_temp)


# ------------------------------------------------------------------ 3
def gen_circle(rnd):
    return [str(rnd.randint(1, 999)) for _ in range(3)] + ['1', '1000']


def solve_circle(s):
    r = float(s.strip())
    pi = 3.14159
    return '%.2f\n%.2f' % (pi * r * r, 2 * pi * r)


problem(PROBLEMS,
        title='圆的面积与周长',
        diff='入门',
        tags=['模拟', '数学'],
        src='经典入门 · 顺序结构',
        desc='给定圆的半径 $r$，计算并输出圆的面积与周长。\n\n'
             '本题约定圆周率 $\\pi = 3.14159$，不要使用 `math.pi`，否则可能因精度差异被判错。',
        inp='一个正整数 $r$（$1 \\le r \\le 1000$）。',
        out='第一行输出面积，第二行输出周长，均**保留 2 位小数**。',
        hint='面积 $= \\pi r^2$，周长 $= 2\\pi r$。',
        sample=('2', '12.57\n12.57'),
        gen=gen_circle,
        solve=solve_circle)


# ------------------------------------------------------------------ 4
def gen_parity(rnd):
    return [str(rnd.randint(0, 10 ** 6)) for _ in range(3)] + ['0', '999999']


def solve_parity(s):
    n = int(s.strip())
    return 'Even' if n % 2 == 0 else 'Odd'


problem(PROBLEMS,
        title='奇偶判断',
        diff='入门',
        tags=['模拟', '数学'],
        src='经典入门 · 分支结构',
        desc='输入一个非负整数，判断它是奇数还是偶数。',
        inp='一个非负整数 $n$（$0 \\le n \\le 10^6$）。',
        out='如果是偶数输出 `Even`，否则输出 `Odd`。',
        hint='`n % 2 == 0` 即为偶数，注意 0 也是偶数。',
        sample=('7', 'Odd'),
        gen=gen_parity,
        solve=solve_parity)


# ------------------------------------------------------------------ 5
def gen_max3(rnd):
    rows = []
    for _ in range(3):
        rows.append(' '.join(str(rnd.randint(-1000, 1000)) for _ in range(3)))
    return rows + ['-5 -5 -5', '1000 -1000 0']


def solve_max3(s):
    return str(max(int(x) for x in s.split()))


problem(PROBLEMS,
        title='三个数的最大值',
        diff='入门',
        tags=['模拟', '枚举'],
        src='经典入门 · 分支结构',
        desc='输入三个整数，输出其中最大的一个。',
        inp='一行三个整数 $a, b, c$（$-1000 \\le a, b, c \\le 1000$），用空格隔开。',
        out='一个整数，表示最大值。',
        hint='可以两两比较，也可以直接 `max(a, b, c)`。',
        sample=('3 9 2', '9'),
        gen=gen_max3,
        solve=solve_max3)


# ------------------------------------------------------------------ 6
def gen_grade(rnd):
    return [str(rnd.randint(0, 100)) for _ in range(3)] + ['0', '100']


def solve_grade(s):
    x = int(s.strip())
    if x >= 90:
        return 'A'
    if x >= 80:
        return 'B'
    if x >= 70:
        return 'C'
    if x >= 60:
        return 'D'
    return 'E'


problem(PROBLEMS,
        title='成绩等级',
        diff='入门',
        tags=['模拟'],
        src='经典入门 · 多分支',
        desc='学校把百分制成绩转换成等级：\n\n'
             '- 90 分及以上：A\n- 80 ~ 89：B\n- 70 ~ 79：C\n- 60 ~ 69：D\n- 60 分以下：E\n\n'
             '给定一个成绩，输出对应等级。',
        inp='一个整数 $s$（$0 \\le s \\le 100$）。',
        out='一个大写字母，表示等级。',
        hint='从高到低依次判断，用 `elif` 可以少写很多条件。',
        sample=('85', 'B'),
        gen=gen_grade,
        solve=solve_grade)


# ------------------------------------------------------------------ 7
def gen_leap(rnd):
    return [str(rnd.randint(1, 3000)) for _ in range(3)] + ['1900', '2000']


def solve_leap(s):
    y = int(s.strip())
    ok = (y % 4 == 0 and y % 100 != 0) or y % 400 == 0
    return 'Yes' if ok else 'No'


problem(PROBLEMS,
        title='闰年判断',
        diff='入门',
        tags=['模拟', '数学'],
        src='经典入门 · 分支结构',
        desc='判断给定的年份是不是闰年。\n\n'
             '闰年的规则是：能被 4 整除但不能被 100 整除，或者能被 400 整除。',
        inp='一个正整数 $y$（$1 \\le y \\le 3000$）。',
        out='是闰年输出 `Yes`，否则输出 `No`。',
        hint='条件写成 `(y % 4 == 0 and y % 100 != 0) or y % 400 == 0`。',
        sample=('2024', 'Yes'),
        gen=gen_leap,
        solve=solve_leap)


# ------------------------------------------------------------------ 8
def gen_hms(rnd):
    return [str(rnd.randint(0, 86399)) for _ in range(3)] + ['0', '86399']


def solve_hms(s):
    t = int(s.strip())
    return '%02d:%02d:%02d' % (t // 3600, t // 60 % 60, t % 60)


problem(PROBLEMS,
        title='秒数换算',
        diff='入门',
        tags=['模拟', '数学'],
        src='经典入门 · 整除与取余',
        desc='把一段时间（以秒为单位）换算成「时:分:秒」的格式。',
        inp='一个非负整数 $t$（$0 \\le t \\le 86399$），表示秒数。',
        out='一行，格式为 `HH:MM:SS`，不足两位要补前导零。',
        hint='`"%02d:%02d:%02d" % (h, m, s)` 会自动补零。',
        sample=('3661', '01:01:01'),
        gen=gen_hms,
        solve=solve_hms)


# ------------------------------------------------------------------ 9
def gen_digitsum(rnd):
    return [str(rnd.randint(100, 999)) for _ in range(3)] + ['100', '999']


def solve_digitsum(s):
    n = int(s.strip())
    return str(n // 100 + n // 10 % 10 + n % 10)


def brute_digitsum(s):
    return str(sum(int(c) for c in s.strip()))


problem(PROBLEMS,
        title='三位数的数位和',
        diff='入门',
        tags=['模拟', '数学'],
        src='经典入门 · 整除与取余',
        desc='给定一个三位数，求它百位、十位、个位上的数字之和。',
        inp='一个三位正整数 $n$（$100 \\le n \\le 999$）。',
        out='一个整数，表示数位和。',
        hint='百位 `n // 100`，十位 `n // 10 % 10`，个位 `n % 10`。',
        sample=('507', '12'),
        gen=gen_digitsum,
        solve=solve_digitsum,
        brute=brute_digitsum)


# ------------------------------------------------------------------ 10
def gen_reverse(rnd):
    return [str(rnd.randint(0, 10 ** 9)) for _ in range(3)] + ['0', '1000000000']


def solve_reverse(s):
    n = s.strip()
    r = int(n[::-1])
    return str(r)


problem(PROBLEMS,
        title='数字反转',
        diff='入门',
        tags=['模拟', '字符串'],
        src='经典入门 · 字符串处理',
        desc='把一个非负整数倒过来输出。\n\n'
             '反转后要去掉前导零，例如 `1200` 反转后是 `21`，`0` 反转后还是 `0`。',
        inp='一个非负整数 $n$（$0 \\le n \\le 10^9$）。',
        out='一个整数，表示反转后的结果。',
        hint='把数字当成字符串切片 `s[::-1]`，再转成整数就能去掉前导零。',
        sample=('1200', '21'),
        gen=gen_reverse,
        solve=solve_reverse)


# ------------------------------------------------------------------ 11
def gen_narc(rnd):
    return [str(rnd.randint(100, 999)) for _ in range(3)] + ['370', '100']


def solve_narc(s):
    n = int(s.strip())
    a, b, c = n // 100, n // 10 % 10, n % 10
    return 'Yes' if a ** 3 + b ** 3 + c ** 3 == n else 'No'


problem(PROBLEMS,
        title='水仙花数判断',
        diff='入门',
        tags=['模拟', '数学', '枚举'],
        src='经典入门 · 数位分解',
        desc='如果一个三位数等于它各位数字的立方和，就称它为「水仙花数」。\n\n'
             '例如 $153 = 1^3 + 5^3 + 3^3$，所以 153 是水仙花数。判断给定的三位数是不是水仙花数。',
        inp='一个三位正整数 $n$（$100 \\le n \\le 999$）。',
        out='是水仙花数输出 `Yes`，否则输出 `No`。',
        hint='先拆出三个数字，再比较 `a**3 + b**3 + c**3 == n`。',
        sample=('153', 'Yes'),
        gen=gen_narc,
        solve=solve_narc)


# ------------------------------------------------------------------ 12
def gen_sum_n(rnd):
    return [str(rnd.randint(1, 10 ** 6)) for _ in range(3)] + ['1', '1000000000']


def solve_sum_n(s):
    n = int(s.strip())
    return str(n * (n + 1) // 2)


problem(PROBLEMS,
        title='1 到 n 的和',
        diff='入门',
        tags=['数学', '模拟'],
        src='经典入门 · 循环与公式',
        desc='求 $1 + 2 + \\cdots + n$ 的值。\n\n'
             '注意 $n$ 可能很大，用循环累加在 Python 里也能过，但公式更快。',
        inp='一个正整数 $n$（$1 \\le n \\le 10^9$）。',
        out='一个整数，表示累加和。',
        hint='等差数列求和：$n(n+1)/2$。Python 的整数不会溢出。',
        sample=('100', '5050'),
        gen=gen_sum_n,
        solve=solve_sum_n)


# ------------------------------------------------------------------ 13
def gen_fact(rnd):
    return [str(rnd.randint(1, 20)) for _ in range(3)] + ['1', '20']


def solve_fact(s):
    n = int(s.strip())
    r = 1
    for i in range(2, n + 1):
        r *= i
    return str(r)


def brute_fact(s):
    return str(math.factorial(int(s.strip())))


problem(PROBLEMS,
        title='n 的阶乘',
        diff='入门',
        tags=['模拟', '数学'],
        src='经典入门 · 循环',
        desc='计算 $n! = 1 \\times 2 \\times \\cdots \\times n$。',
        inp='一个正整数 $n$（$1 \\le n \\le 20$）。',
        out='一个整数，表示 $n!$。',
        hint='`range(2, n + 1)` 从 2 开始乘，可以少一次无用的乘法。',
        sample=('5', '120'),
        gen=gen_fact,
        solve=solve_fact,
        brute=brute_fact)


# ------------------------------------------------------------------ 14
def gen_table(rnd):
    return [str(rnd.randint(1, 9)) for _ in range(5)]


def solve_table(s):
    n = int(s.strip())
    rows = []
    for i in range(1, n + 1):
        rows.append(' '.join('%d*%d=%d' % (j, i, i * j) for j in range(1, i + 1)))
    return '\n'.join(rows)


problem(PROBLEMS,
        title='乘法口诀表',
        diff='入门',
        tags=['模拟'],
        src='经典入门 · 双重循环',
        desc='输出 $n$ 行的乘法口诀表。\n\n'
             '第 $i$ 行包含 $i$ 个等式，形如 `1*3=3 2*3=6 3*3=9`，等式之间用一个空格隔开，行末不要多输出空格。',
        inp='一个整数 $n$（$1 \\le n \\le 9$）。',
        out='共 $n$ 行，第 $i$ 行有 $i$ 个等式。',
        hint='外层循环枚举行 $i$，内层循环枚举列 $j$（$1 \\le j \\le i$）。',
        sample=('3', '1*1=1\n1*2=2 2*2=4\n1*3=3 2*3=6 3*3=9'),
        gen=gen_table,
        solve=solve_table)


# ------------------------------------------------------------------ 15
def gen_tri(rnd):
    return [str(rnd.randint(1, 30)) for _ in range(5)]


def solve_tri(s):
    n = int(s.strip())
    return '\n'.join('*' * i for i in range(1, n + 1))


problem(PROBLEMS,
        title='直角三角形图案',
        diff='入门',
        tags=['模拟'],
        src='经典入门 · 双重循环',
        desc='输出一个由 `*` 组成的直角三角形，第 $i$ 行有 $i$ 个星号。',
        inp='一个正整数 $n$（$1 \\le n \\le 30$）。',
        out='共 $n$ 行，第 $i$ 行是 $i$ 个连续的 `*`。',
        hint='Python 里 `"*" * i` 可以直接得到 $i$ 个星号。',
        sample=('3', '*\n**\n***'),
        gen=gen_tri,
        solve=solve_tri)


# ------------------------------------------------------------------ 16
def gen_prime(rnd):
    return [str(rnd.randint(1, 10 ** 6)) for _ in range(3)] + ['1', '999999937']


def solve_prime(s):
    n = int(s.strip())
    if n < 2:
        return 'No'
    if n % 2 == 0:
        return 'Yes' if n == 2 else 'No'
    i = 3
    while i * i <= n:
        if n % i == 0:
            return 'No'
        i += 2
    return 'Yes'


problem(PROBLEMS,
        title='素数判断',
        diff='入门',
        tags=['数学', '枚举', '数论'],
        src='经典入门 · 试除法',
        desc='判断一个正整数是不是素数。素数是大于 1 且只能被 1 和它本身整除的整数。',
        inp='一个正整数 $n$（$1 \\le n \\le 10^9$）。',
        out='是素数输出 `Yes`，否则输出 `No`。',
        hint='只需要试除到 $\\sqrt{n}$，即 `i * i <= n`，否则会超时。',
        sample=('17', 'Yes'),
        gen=gen_prime,
        solve=solve_prime)


# ------------------------------------------------------------------ 17
def gen_gcd(rnd):
    return ['%d %d' % (rnd.randint(1, 10 ** 6), rnd.randint(1, 10 ** 6)) for _ in range(3)] + \
           ['1 1', '999983 1000000']


def solve_gcd(s):
    a, b = map(int, s.split())
    while b:
        a, b = b, a % b
    return str(a)


def brute_gcd(s):
    a, b = map(int, s.split())
    return str(math.gcd(a, b))


problem(PROBLEMS,
        title='最大公约数',
        diff='入门',
        tags=['数学', '数论', '递归'],
        src='经典入门 · 辗转相除法',
        desc='求两个正整数的最大公约数。',
        inp='一行两个正整数 $a, b$（$1 \\le a, b \\le 10^6$），用空格隔开。',
        out='一个整数，表示最大公约数。',
        hint='辗转相除法：`while b: a, b = b, a % b`，循环结束时 $a$ 就是答案。',
        sample=('12 18', '6'),
        gen=gen_gcd,
        solve=solve_gcd,
        brute=brute_gcd)


# ------------------------------------------------------------------ 18
def gen_lcm(rnd):
    return ['%d %d' % (rnd.randint(1, 10 ** 5), rnd.randint(1, 10 ** 5)) for _ in range(3)] + \
           ['1 100000', '99991 99989']


def solve_lcm(s):
    a, b = map(int, s.split())
    x, y = a, b
    while y:
        x, y = y, x % y
    return str(a // x * b)


def brute_lcm(s):
    a, b = map(int, s.split())
    return str(a * b // math.gcd(a, b))


problem(PROBLEMS,
        title='最小公倍数',
        diff='入门',
        tags=['数学', '数论'],
        src='经典入门 · 最大公约数',
        desc='求两个正整数的最小公倍数。',
        inp='一行两个正整数 $a, b$（$1 \\le a, b \\le 10^5$），用空格隔开。',
        out='一个整数，表示最小公倍数。',
        hint='先求最大公约数 $g$，答案就是 $a / g \\times b$。先除后乘可以避免中间结果过大。',
        sample=('4 6', '12'),
        gen=gen_lcm,
        solve=solve_lcm,
        brute=brute_lcm)


# ------------------------------------------------------------------ 19
def gen_swap(rnd):
    return ['%d %d' % (rnd.randint(-10 ** 9, 10 ** 9), rnd.randint(-10 ** 9, 10 ** 9))
            for _ in range(3)] + ['0 0', '-1 1']


def solve_swap(s):
    a, b = map(int, s.split())
    return '%d %d' % (b, a)


problem(PROBLEMS,
        title='交换两个整数',
        diff='入门',
        tags=['模拟'],
        src='经典入门 · 输入输出',
        desc='读入两个整数，按相反的顺序输出。',
        inp='一行两个整数 $a, b$（$|a|, |b| \\le 10^9$），用空格隔开。',
        out='一行两个整数，先输出 $b$，再输出 $a$，用空格隔开。',
        hint='Python 可以写成 `a, b = b, a`，也可以直接按相反顺序输出。',
        sample=('3 8', '8 3'),
        gen=gen_swap,
        solve=solve_swap)


# ------------------------------------------------------------------ 20
def gen_revstr(rnd):
    pool = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 '
    out = []
    for _ in range(4):
        out.append(''.join(rnd.choice(pool) for _ in range(rnd.randint(1, 40))).strip() or 'a')
    out.append('Hello World')
    return out


def solve_revstr(s):
    return s.rstrip('\n')[::-1]


problem(PROBLEMS,
        title='字符串反转',
        diff='入门',
        tags=['字符串', '模拟'],
        src='经典入门 · 字符串切片',
        desc='输入一行字符串（可能包含空格），把它倒序输出。',
        inp='一行字符串，长度不超过 1000，可能包含空格。',
        out='一行，表示反转后的字符串。',
        hint='用 `sys.stdin.read()` 或 `input()` 读入整行，再切片 `[::-1]`。',
        sample=('Hello World', 'dlroW olleH'),
        gen=gen_revstr,
        solve=solve_revstr)


# ------------------------------------------------------------------ 21
def gen_charclass(rnd):
    pool = 'abcXYZ019 !?,;'
    out = []
    for _ in range(4):
        out.append(''.join(rnd.choice(pool) for _ in range(rnd.randint(1, 30))))
    out.append('Ab1 !')
    return out


def solve_charclass(s):
    s = s.rstrip('\n')
    up = sum(1 for c in s if 'A' <= c <= 'Z')
    low = sum(1 for c in s if 'a' <= c <= 'z')
    dig = sum(1 for c in s if '0' <= c <= '9')
    return '%d %d %d %d' % (up, low, dig, len(s) - up - low - dig)


problem(PROBLEMS,
        title='字符分类统计',
        diff='入门',
        tags=['字符串', '模拟'],
        src='经典入门 · 字符判断',
        desc='统计一行字符串中大写字母、小写字母、数字字符和其他字符的个数。',
        inp='一行字符串，长度不超过 1000。',
        out='一行四个整数，依次是大写字母、小写字母、数字、其他字符的个数，用空格隔开。',
        hint='用 `"A" <= c <= "Z"` 这样的区间判断，比维护一堆字符集合更简单。',
        sample=('Ab1 !', '1 1 1 2'),
        gen=gen_charclass,
        solve=solve_charclass)


# ------------------------------------------------------------------ 22
def gen_arrsum(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(1, 100)
        out.append('%d\n%s' % (n, ' '.join(str(rnd.randint(-10 ** 4, 10 ** 4)) for _ in range(n))))
    out.append('1\n5')
    out.append('4\n-1 -2 -3 -4')
    return out


def solve_arrsum(s):
    parts = s.split()
    n = int(parts[0])
    a = [int(x) for x in parts[1:1 + n]]
    return '%d\n%.2f' % (sum(a), sum(a) / n)


problem(PROBLEMS,
        title='数组求和与平均值',
        diff='入门',
        tags=['模拟', '数学'],
        src='经典入门 · 一维数组',
        desc='给定 $n$ 个整数，求它们的和与平均值。',
        inp='第一行一个正整数 $n$（$1 \\le n \\le 100$）。\n\n'
            '第二行 $n$ 个整数，绝对值不超过 $10^4$，用空格隔开。',
        out='第一行输出总和（整数），第二行输出平均值，**保留 2 位小数**。',
        hint='平均值用 `sum(a) / n`，不要用整除 `//`。',
        sample=('4\n1 2 3 4', '10\n2.50'),
        gen=gen_arrsum,
        solve=solve_arrsum)


# ------------------------------------------------------------------ 23
def gen_maxidx(rnd):
    out = []
    for _ in range(3):
        n = rnd.randint(1, 50)
        out.append('%d\n%s' % (n, ' '.join(str(rnd.randint(-100, 100)) for _ in range(n))))
    out.append('3\n5 5 1')
    out.append('1\n-7')
    return out


def solve_maxidx(s):
    parts = s.split()
    n = int(parts[0])
    a = [int(x) for x in parts[1:1 + n]]
    best = 0
    for i in range(1, n):
        if a[i] > a[best]:
            best = i
    return '%d %d' % (a[best], best + 1)


problem(PROBLEMS,
        title='最大值与下标',
        diff='入门',
        tags=['模拟', '枚举'],
        src='经典入门 · 顺序查找',
        desc='给定 $n$ 个整数，找出最大值，以及它**第一次出现**的位置（位置从 1 开始编号）。',
        inp='第一行一个正整数 $n$（$1 \\le n \\le 50$）。\n\n'
            '第二行 $n$ 个整数，绝对值不超过 100。',
        out='一行两个整数：最大值和它的下标。如果最大值出现多次，输出第一次出现的下标。',
        hint='用严格大于 `>` 更新答案，遇到相等时不更新，就能保留第一次出现的位置。',
        sample=('3\n5 5 1', '5 1'),
        gen=gen_maxidx,
        solve=solve_maxidx)


# ------------------------------------------------------------------ 24
def gen_triangle(rnd):
    out = []
    for _ in range(3):
        a = rnd.randint(1, 20)
        b = rnd.randint(1, 20)
        c = rnd.randint(1, 20)
        out.append('%d %d %d' % (a, b, c))
    out.append('3 4 5')
    out.append('1 2 3')
    return out


def solve_triangle(s):
    a, b, c = map(int, s.split())
    if a + b <= c or a + c <= b or b + c <= a:
        return 'No'
    p = (a + b + c) / 2
    area = math.sqrt(max(0.0, p * (p - a) * (p - b) * (p - c)))
    return '%.2f' % area


problem(PROBLEMS,
        title='三角形判定与面积',
        diff='入门',
        tags=['数学', '模拟'],
        src='经典入门 · 分支与海伦公式',
        desc='给定三条边的长度，先判断能否构成三角形；能构成则用海伦公式求面积。\n\n'
             '海伦公式：$p = (a+b+c)/2$，面积 $= \\sqrt{p(p-a)(p-b)(p-c)}$。',
        inp='一行三个正整数 $a, b, c$（$1 \\le a, b, c \\le 100$）。',
        out='能构成三角形则输出面积，**保留 2 位小数**；否则输出 `No`。',
        hint='两边之和必须严格大于第三边；`math.sqrt` 用于开方。',
        sample=('3 4 5', '6.00'),
        gen=gen_triangle,
        solve=solve_triangle)
