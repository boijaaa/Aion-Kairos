"""Play single runs of results/runs.csv again with plain lists, then make runs of its own with other random numbers and compare the rates.
Does not use gcc, engine.c or run.py. Python 3.10+."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
import math
import random
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
GATE1, GATE2 = list(combinations(range(4), 2)), list(combinations(range(5), 2))
PARTS = [(set(GATE1[j // 80]), set(GATE2[j // 8 % 10]), format(j % 8, '03b')) for j in range(480)]
EVERY = range(480)


def answers(j):
    """0-15: what comes out for each input; 16-31: can flipping one inner gate change that"""
    one, two, kinds = PARTS[j]
    join = {'0': all, '1': any}

    def out(x, flip):
        z = [b == '1' for b in format(x, '04b')]
        z.append(join[kinds[0]](z[i] for i in one) != (flip == 1))
        return join[kinds[2]]([z[4], join[kinds[1]](z[i] for i in two) != (flip == 2)])
    return tuple([int(out(x, 0)) for x in range(16)] + [int(out(x, 0) != out(x, 1) or out(x, 0) != out(x, 2)) for x in range(16)])


ANS = [answers(j) for j in EVERY]
SHARE = Counter(ANS)
COMMON = [Counter(a[q] for a in ANS) for q in range(32)]                                 # how many circuits give each answer
TELLING = [q for q in range(32) if len(COMMON[q]) == 2]                                  # the other two places say nothing: every circuit has the same answer there
APART = [[sum(x != y for x, y in zip(a, b)) for b in ANS] for a in ANS]
EDITS = [[len(a[0] - b[0]) + len(a[1] - b[1]) + sum(x != y for x, y in zip(a[2], b[2])) for b in PARTS] for a in PARTS]
micro = [0] + [math.floor(1e6 * math.log(x) + .5) for x in range(1, 40)]


class Dice:
    """the random numbers of engine.c"""
    def __init__(self, seed):
        self.s = seed
        for _ in range(3):
            self()

    def __call__(self):
        m = 2 ** 64 - 1
        self.s = z = (self.s + 0x9E3779B97F4A7C15) & m
        z = (z ^ z >> 30) * 0xBF58476D1CE4E5B9 & m
        z = (z ^ z >> 27) * 0x94D049BB133111EB & m
        return ((z ^ z >> 31) >> 11) * 2.0 ** -53


def trial(u, near=0, fresh=0, make=0):
    """one name to find, one set of proposals of each kind, every way of searching: (proposals, told, next) -> where, seen, places, looks, gap at eight, left after five, side"""
    draw = lambda items: items[int(u() * len(items))]                                   # items are always in ascending order
    apart, other = EDITS if near else APART, EDITS if near or make else APART           # for the proposals, and for the next look
    target, centre = int(u() * 480), int(u() * 480)
    truth, members = ANS[target], []
    for d in range(33):
        ring = [j for j in EVERY if apart[centre][j] == d]
        if len(members) + len(ring) > 240:
            while len(members) < 240:
                j = draw(ring)
                ring.remove(j)
                members.append(j)
            break
        members += ring
    members.sort()
    where = 'inside' if any(ANS[j] == truth for j in members) else 'outside'
    first, proposals = draw(members), {'none': []}
    for kind in ('alike', 'scattered'):
        five = [first]
        for _ in range(4):
            rest = [j for j in members if ANS[j] not in {ANS[c] for c in five}]
            far = {j: apart[first][j] if kind == 'alike' else -min(apart[c][j] for c in five) for j in rest}
            five.append(draw([j for j in rest if far[j] == min(far.values())]))
        for i in range(4, 0, -1):
            j = int(u() * (i + 1))
            five[i], five[j] = five[j], five[i]
        proposals[kind] = five

    def place(j, told, rarest, places):
        """the place that is told when j is rejected"""
        fit = [q for q in TELLING if (ANS[j][q] == truth[q]) == (told == 'fits')]
        if rarest or fresh:
            fit = [q for q in fit if q not in places] or fit
        if rarest:
            few = min(COMMON[q][truth[q]] for q in fit)
            fit = [q for q in fit if COMMON[q][truth[q]] == few]
        return draw(fit)

    out = {}
    for start, five in proposals.items():
        for told in ('wrong', 'fits'):
            for rarest in (False, True):
                seen0, places0 = [], []
                for j in five:
                    seen0.append(j)
                    if ANS[j] == truth:
                        break
                    places0.append(place(j, told, rarest, places0))
                for style in ('like the rejected', 'any', 'unlike the rejected') + (() if rarest else ('likeliest',)):
                    seen, places, left, side = seen0[:], places0[:], '', ''
                    while not seen or ANS[seen[-1]] != truth:
                        gone = {ANS[j] for j in seen}
                        fits = [j for j in EVERY if ANS[j] not in gone and all(ANS[j][q] == truth[q] for q in places)]
                        if len(seen) == 5:
                            left = len(fits)
                        total = {j: sum(other[s][j] for s in seen) for j in fits}
                        if style == 'any':
                            choice = fits
                        elif style == 'likeliest':                                       # a place is told with chance 1 / (number of such places)
                            ways = {j: sum(micro[APART[s][j] if told == 'wrong' else len(TELLING) - APART[s][j]] for s in seen) - micro[SHARE[ANS[j]]] for j in fits}
                            choice = [j for j in fits if ways[j] == min(ways.values())]
                        else:
                            end = (min if style[0] == 'l' else max)(total.values())
                            choice = [j for j in fits if total[j] == end]
                        j = draw(choice)
                        if style == 'likeliest' and len(seen) == 5:
                            others = [i for i in fits if ANS[i] != ANS[j]]
                            side = sum(1 if total[i] < total[j] else .5 if total[i] == total[j] else 0 for i in others) / len(others) if others else ''
                        seen.append(j)
                        if ANS[j] != truth:
                            places.append(place(j, told, rarest, places))
                    gap = min(APART[j][target] for j in seen[:8]) if len(seen) > 8 else 0
                    out[start, told, ('rarest told, ' + {'l': 'like', 'a': 'any', 'u': 'unlike'}[style[0]]) if rarest else style] = [where, seen, places, len(seen), gap, left or 0, side]
    return out


def table(name):
    with (HERE / 'results' / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


if __name__ == '__main__':
    runs, looks, last = 0, 0, None
    for r in table('runs'):
        key = (r['seed'], r['near'], r['fresh'], r['make'])
        if key != last:
            got, last, runs = trial(Dice(int(r['seed'])), int(r['near']), int(r['fresh']), int(r['make'])), key, runs + 1
        where, seen, places, n, gap, left, side = got[r['proposals'], r['told'], r['next']]
        assert (where, ' '.join(map(str, seen)), ' '.join(map(str, places + [-1])), n, gap, left) == (r['target'], r['seen'], r['places'], int(r['looks']), int(r['gap_at_eight']), int(r['left_after_five'])), (key, r['proposals'], r['told'], r['next'])
        assert (side == '') == (r['side'] == '') and (side == '' or abs(side - float(r['side'])) < 1e-5), (key, r['proposals'], r['told'], r['next'])
        looks += n
    print('played', runs, 'runs again in every way,', looks, 'looks: identical', flush=True)
    if (HERE / 'results' / 'outcomes.csv').exists() and len(sys.argv) < 2:
        rng, n, worst, compared = random.Random(2028), 1000, 0, 0
        many = {v: [trial(rng.random, make=k) for _ in range(n)] for k, v in enumerate(('main', 'next look by wiring'))}
        for r in table('outcomes'):
            if r['version'] in many:
                rows = [x for x in (t[r['proposals'], r['told'], r['next']] for t in many[r['version']]) if r['target'] in ('all', x[0])]
                k, p = len(rows), float(r['reached_pct']) / 100
                m = sum(x[3] for x in rows) / k
                worst = max(worst, abs(sum(x[3] <= 8 for x in rows) / k - p) / (p * (1 - p) / k) ** .5, abs(m - float(r['looks_until_reached'])) / (sum((x[3] - m) ** 2 for x in rows) / k / k) ** .5)
                compared += 2
        print(2 * n, 'runs of its own with other random numbers,', compared, 'numbers compared: the largest difference from results/outcomes.csv is', round(worst, 2), 'standard errors')
        assert worst < 5
