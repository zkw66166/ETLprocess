# -*- coding: utf-8 -*-
# 生成相邻键组合密码候选（6位与8位）
# 输出文件：candidates_6.txt, candidates_8.txt

from itertools import product

# 数字行以及邻接
digits = "1234567890"

def sequences_linear(seq, length):
    out = set()
    # 顺序滑动
    for i in range(len(seq) - length + 1):
        out.add(seq[i:i+length])
    # 逆序滑动
    r = seq[::-1]
    for i in range(len(r) - length + 1):
        out.add(r[i:i+length])
    return out

def sequences_repeat(chars, length):
    return {c*length for c in chars}

def sequences_step(seq, length, step=2, wrap=False):
    # 例如 135 / 246 / 1357
    out = set()
    base = seq + (seq if wrap else "")
    for start in range(len(seq)):
        s = base[start: start + step*(length-1) + 1: step]
        if len(s) == length:
            out.add(s)
    return out

digit3 = set()
digit3 |= sequences_linear(digits, 3)
digit3 |= sequences_repeat(digits, 3)
digit3 |= sequences_step(digits, 3, step=2, wrap=True)

digit4 = set()
digit4 |= sequences_linear(digits, 4)
digit4 |= sequences_repeat(digits, 4)
digit4 |= sequences_step(digits, 4, step=2, wrap=True)

# 字母邻接：定义若干“路径”
rows = ["qwerty", "asdfgh", "zxcvbn", "yuiop", "hjkl"]
diagonals3 = ["qaz", "wsx", "edc", "rfv", "tgb", "yhn", "ujm"]
# 延伸4位（近似）：每个加一个相邻
diagonals4 = ["qazx", "wsxc", "edcv", "rfvb", "tgbn", "yhnm", "ujmi"]

def letter_sequences_from_rows(rows, length):
    out = set()
    for row in rows:
        out |= sequences_linear(row, length)
        out |= sequences_linear(row[::-1], length)
    return out

letters = "qwertyuiopasdfghjklzxcvbnm"

letter3 = set()
letter3 |= letter_sequences_from_rows(rows, 3)
letter3 |= set(diagonals3)
letter3 |= sequences_repeat(letters, 3)

letter4 = set()
letter4 |= letter_sequences_from_rows(rows, 4)
letter4 |= set(diagonals4)
letter4 |= sequences_repeat(letters, 4)

# 组合拼接
def combine(blockA, blockB):
    return {a + b for a, b in product(blockA, blockB)}

c6 = set()
c6 |= combine(digit3, letter3)  # DDDaaa
c6 |= combine(letter3, digit3)  # aaaDDD

c8 = set()
c8 |= combine(digit4, letter4)  # DDDDaaaa
c8 |= combine(letter4, digit4)  # aaaaDDDD

# 导出
with open("candidates_6.txt", "w", encoding="utf-8") as f:
    for s in sorted(c6):
        f.write(s + "\n")

with open("candidates_8.txt", "w", encoding="utf-8") as f:
    for s in sorted(c8):
        f.write(s + "\n")

print("6位候选数：", len(c6))
print("8位候选数：", len(c8))
