"""480個の小さな回路と、回路どうしの距離と、「合っている箇所」を指摘する規則。

手順書の第1節と第3節を、書いてあるとおりに書き下したもの。標準ライブラリだけを使う。
"""
from itertools import combinations, product

PARTS = list(product(combinations(range(4), 2),
                     combinations(range(5), 2),
                     product((0, 1), repeat=3)))
N = len(PARTS)


def output(part, bits, turned=None):
    """1つの回路に4ビットを入れたときの最終出力。turned が 0 なら第1、1 なら第2ゲートの出力だけを反転する。"""
    first, second, kinds = part

    def gate(number, x, y):
        value = (x | y) if kinds[number] else (x & y)              # 0 は AND、1 は OR
        return 1 - value if number == turned else value

    signals = [*bits, gate(0, *(bits[i] for i in first))]          # 第1ゲートの出力が5番目の信号
    return gate(2, signals[4], gate(1, *(signals[i] for i in second)))


def answer_row(part):
    """32問の答え。前半16問は通常の出力、後半16問は、内側のゲートを片方だけ反転したときに出力が変わるか。"""
    usual, moved = [], []
    for bits in product((0, 1), repeat=4):
        usual.append(output(part, bits))
        moved.append(int(any(output(part, bits, turned) != usual[-1] for turned in (0, 1))))
    return tuple(usual + moved)


def edit_distance(one, other):
    """配線とゲートの違い。入力の組は、相手にない入力を片側から数える。"""
    wires = sum(len(set(one[k]) - set(other[k])) for k in (0, 1))
    return wires + sum(x != y for x, y in zip(one[2], other[2]))


ANSWERS = [answer_row(part) for part in PARTS]
APART = [[sum(x != y for x, y in zip(a, b)) for b in ANSWERS] for a in ANSWERS]
EDITS = [[edit_distance(a, b) for b in PARTS] for a in PARTS]
SHARE = [[sum(row[q] == value for row in ANSWERS) for value in (0, 1)] for q in range(32)]      # いつも全480回路で数える
VARYING = [q for q in range(32) if min(SHARE[q]) > 0]                                           # 答えが一定の問いを除く


def pointable(rejected, circuit, told):
    """C(p, j, H)。circuit が正解だとして、rejected を棄却するときに指摘され得る箇所(番号順)。told はその手より前の指摘。"""
    row, other = ANSWERS[circuit], ANSWERS[rejected]
    agreed = [q for q in VARYING if row[q] == other[q]]
    pool = [q for q in agreed if q not in told] or agreed
    fewest = min(SHARE[q][row[q]] for q in pool)
    return [q for q in pool if SHARE[q][row[q]] == fewest]
