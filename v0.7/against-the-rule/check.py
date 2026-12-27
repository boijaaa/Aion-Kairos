"""Replay results/runs.csv one run at a time in plain Python, without gcc or engine.c. Python 3.10+."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
P4, P5 = list(combinations(range(4), 2)), list(combinations(range(5), 2))
PARTS = [(a, b, x, y, z) for a in range(6) for b in range(10) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
INDEX = {p: i for i, p in enumerate(PARTS)}
M64 = 2 ** 64 - 1


def ending(c, x, flip=None):
    v = [x >> 3 & 1, x >> 2 & 1, x >> 1 & 1, x & 1]
    gate = lambda s, t, either: s | t if either else s & t
    p = gate(v[P4[c[0]][0]], v[P4[c[0]][1]], c[2]) ^ (flip == 'first')
    v.append(p)
    q = gate(v[P5[c[1]][0]], v[P5[c[1]][1]], c[3]) ^ (flip == 'second')
    return gate(p, q, c[4])


ANS = [tuple([ending(c, x) for x in range(16)] + [int(any(ending(c, x, f) != ending(c, x) for f in ('first', 'second'))) for x in range(16)]) for c in PARTS]
ONES = [[j for j in range(480) if ANS[j][q]] for q in range(32)]


class Dice:
    def __init__(self, s):
        self.s = s & M64

    def __call__(self):
        self.s = x = (self.s + 0x9E3779B97F4A7C15) & M64
        x = (x ^ x >> 30) * 0xBF58476D1CE4E5B9 & M64
        x = (x ^ x >> 27) * 0x94D049BB133111EB & M64
        return ((x ^ x >> 31) >> 11) * 2.0 ** -53


def change(j, k, v):
    c = list(PARTS[j])
    c[k] = v
    return INDEX[tuple(c)]


def norm(p):
    z = 0.0
    for x in p:
        z += x
    return [x / z for x in p]


def total(p, places):
    z = 0.0
    for j in places:
        z += p[j]
    return z


def play(rule, read, fill, gain, seed, i, passes=.7, thinks=.9, trust=.9):
    u = Dice(seed * 1000003 + i * 7919)
    for _ in range(3):
        u()
    w, goal, fixed = int(u() * 480), int(u() * 480), int(u() * 5) if rule else -1
    while rule and any(PARTS[j][fixed] == PARTS[w][fixed] and ANS[j] == ANS[goal] for j in range(480)):
        w, goal, fixed = int(u() * 480), int(u() * 480), int(u() * 5)
    belief = [1 / 480] * 480
    for t in range(20):
        for step in 'IOMI':
            if step == 'I':
                best, k = -1, 0
                for part in range(5):
                    d = total(belief, [j for j in range(480) if PARTS[j][part] != PARTS[goal][part]])
                    if d > best + 1e-12:
                        best, k = d, part
                if u() < passes and k != fixed:
                    w = change(w, k, PARTS[goal][k])
                new = [0.0] * 480
                for j in range(480):
                    new[change(j, k, PARTS[goal][k])] += thinks * belief[j]
                    new[j] += (1 - thinks) * belief[j]
                belief = new
            elif step == 'O':
                e, best, q, ties = [total(belief, x) for x in ONES], -1, 0, 0
                for a in range(32):
                    d = min(e[a], 1 - e[a])
                    if d > best + 1e-9:
                        best, q, ties = d, a, 1
                    elif d > best - 1e-9:
                        ties += 1
                        if u() * ties < 1:
                            q = a
                if u() < read:
                    v = ANS[w][q]
                elif fill:
                    v = int(e[q] > .5)
                else:
                    continue
                belief = norm([p * (trust if ANS[j][q] == v else 1 - trust) for j, p in enumerate(belief)])
            else:
                belief = norm([p ** gain if p > 0 else 0.0 for p in belief])
        if total(belief, [j for j in range(480) if ANS[j] == ANS[goal]]) >= .95:
            return t + 1, int(ANS[w] == ANS[goal])
    return 0, 0


if __name__ == '__main__':
    n = bad = 0
    with (HERE / 'results' / 'runs.csv').open(encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f):
            got = play(int(r['rule']), float(r['reply_readable']), int(r['fill']), float(r['gain']), int(r['seed']), int(r['run']))
            n, bad = n + 1, bad + (got != (int(r['ended_in_round']), int(r['truly_reached'])))
    print('replayed', n, 'runs, different:', bad)
    assert not bad
