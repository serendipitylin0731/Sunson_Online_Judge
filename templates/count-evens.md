---
# 本样板按测试点计分。整包的根目录包含题面、main.py 和配对的 .in、.out 文件。
# 导入后可在「编辑题目 → 分项分值」设置各测试点的分值。
difficulty: 水题
tags: 模拟, 数学
time_limit: 1000
memory_limit: 256
source: 代码填空样板
score_mode: tests
visible: true
contest_only: false
---

## 题目描述

给定一组整数，统计其中有多少个偶数。请补全代码中的两个空。第一个空判断当前整数是否为偶数，第二个空计算计数器的新值。

## 输入格式

一行 $1$ 到 $1000$ 个整数，用空格分隔。每个整数的绝对值不超过 $10^9$。

## 输出格式

输出一个整数，表示偶数的个数。

## 样例输入 1

```text
3 8 -2 7 0
```

## 样例输出 1

```text
3
```

## 提示

一个整数能被 $2$ 整除时，它就是偶数。$0$ 也是偶数。

每个空填写一个单行 Python 表达式。填写后可点击「运行样例测评」检查本题样例。单行填空中出现半角或全角分号会判为 `VOID`（违规）。

## 代码模板

```python
numbers = list(map(int, input().split()))
count = 0
for number in numbers:
    if {{填空}}:
        count = {{填空}}
print(count)
```
