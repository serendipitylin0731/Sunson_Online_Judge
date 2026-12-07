---
difficulty: 水题
tags: 数学
time_limit: 1000
memory_limit: 256
source: 按空计分样板
score_mode: blanks
visible: true
contest_only: false
---

## 题目描述

给定一个两位正整数 $n$，分别求出它的十位数字和个位数字。请在两个空中填入对应的 Python 表达式。

## 输入格式

输入一行，包含一个整数 $n$（$10 \le n \le 99$）。

## 输出格式

输出十位数字和个位数字，用一个空格分隔。

## 样例输入 1

```text
47
```

## 样例输出 1

```text
4 7
```

## 提示

可以用整除和取余得到两个数字。在运算符两侧加空格或省略空格都可以。

## 代码模板

```python
n = int(input())
tens = {{填空}}
ones = {{填空}}
print(tens, ones)
```
