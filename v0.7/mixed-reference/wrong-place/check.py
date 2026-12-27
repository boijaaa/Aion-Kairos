"""Play single runs of results/runs.csv again with plain lists and sets, then make runs of its own with other random numbers and compare the rates.
Does not use gcc, engine.c or run.py. Python 3.10+."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
import random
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
APART = [[sum(x != y for x, y in zip(a, b)) for b in ANS] for a in ANS]
EDITS = [[len(a[0] - b[0]) + len(a[1] - b[1]) + sum(x != y for x, y in zip(a[2], b[2])) for b in PARTS] for a in PARTS]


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


def trial(u, near=0, fresh=0):
    """one name to find, one Claude, and every way of looking for it: (way, proposals) -> what was seen, what was said, looks, gap at eight, candidates after five"""
    draw = lambda items: items[int(u() * len(items))]                                   # items are always in ascending order
    apart = EDITS if near else APART
    target, centre = int(u() * 480), int(u() * 480)
    members, ring = [], []
    for d in range(33):
        ring = [j for j in EVERY if apart[centre][j] == d]
        if len(members) + len(ring) > 240:
            break
        members += ring
    while len(members) < 240:
        j = draw(ring)
        ring.remove(j)
        members.append(j)
    members.sort()
    truth, out = ANS[target], {}
    where = 'inside' if any(ANS[j] == truth for j in members) else 'outside'

    def look(way, proposals, reasons=True, forget=False, stop=None):
        seen, said, known, best, gaps, left = [], [], {}, 99, {}, None
        fits = lambda j: all(ANS[j][q] == v for q, v in known.items()) and ANS[j] not in done
        done = set()
        while True:
            if len(seen) == 5:
                if forget:
                    known = {}
                left = sum(map(fits, EVERY))
            if stop and len(seen) == stop:
                break
            j = proposals[len(seen)] if len(seen) < len(proposals) else draw([j for j in EVERY if fits(j)])
            seen.append(j)
            if ANS[j] == truth:
                said.append(-1)
                break
            best = min(best, APART[j][target])
            gaps[len(seen)] = best
            wrong = [q for q in range(32) if ANS[j][q] != truth[q]]
            if reasons:
                new = [q for q in wrong if q not in known]
                q = draw(new if fresh and new else wrong)
                known[q] = truth[q]
                said.append(q)
            else:
                said.append(-1)
            done.add(ANS[j])
        reached = len(seen) if ANS[seen[-1]] == truth else 0
        looks = reached
        if not reasons and not (reached and reached <= len(proposals)):                 # without reasons: the mean over every order in which the rest could come
            m = SHARE[truth]
            looks = 6 + sum(s / (s + m) for a, s in SHARE.items() if a != truth and a not in {ANS[p] for p in proposals})
        out[way] = [where, seen, said, reached, looks, gaps.get(8, 0) if not reached or reached > 8 else 0, left or 0]

    look(('2 search from the start', ''), [])
    first = draw(members)
    for kind in ('alike', 'scattered', 'any'):
        five = [first]
        for _ in range(4):
            rest = [j for j in members if ANS[j] not in {ANS[c] for c in five}]
            if kind == 'alike':
                d = min(apart[first][j] for j in rest)
                rest = [j for j in rest if apart[first][j] == d]
            elif kind == 'scattered':
                far = {j: min(apart[c][j] for c in five) for j in rest}
                rest = [j for j in rest if far[j] == max(far.values())]
            five.append(draw(rest))
        for i in range(4, 0, -1):
            j = int(u() * (i + 1))
            five[i], five[j] = five[j], five[i]
        gap = min(APART[c][target] for c in five)
        out['1 nearest of the five', kind] = [where, five, [], 0 if gap else 8, 5, gap, 0]
        look(('3 reject, then search', kind), five)
        look(('4 reject without reasons', kind), five, reasons=False, stop=20)
        look(('5 reject, forget, then search', kind), five, forget=True)
    return out


def table(name):
    with (HERE / 'results' / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


if __name__ == '__main__':
    runs, looks, last = 0, 0, None
    for r in table('runs'):
        key = (r['seed'], r['near'], r['fresh'])
        if key != last:
            got, last, runs = trial(Dice(int(r['seed'])), int(r['near']), int(r['fresh'])), key, runs + 1
        where, seen, said, reached, n, gap, left = got[r['way'], r['proposals']]
        assert (where, ' '.join(map(str, seen)), ' '.join(map(str, said)), gap, left) == (r['target'], r['seen'], r['said'], int(r['gap_at_eight']), int(r['left_after_five'])), (key, r['way'], r['proposals'])
        assert (reached if reached <= 20 else 0) == int(r['reached']) and abs(n - float(r['looks'])) < 1e-5, (key, r['way'], r['proposals'])
        looks += len(seen)
    print('played', runs, 'runs again in every way,', looks, 'looks: identical')
    if (HERE / 'results' / 'outcomes.csv').exists():
        rng, n = random.Random(2027), 3000
        many, worst = [trial(rng.random) for _ in range(n)], 0
        for r in table('outcomes'):
            if r['version'] == 'main':
                rows = [t[r['way'], r['proposals']] for t in many]
                rows = [x for x in rows if r['target'] in ('all', x[0])]
                k, p = len(rows), float(r['reached_pct']) / 100
                hit = sum(0 < x[3] <= 8 for x in rows) / k
                if p:
                    worst = max(worst, abs(hit - p) / (p * (1 - p) / k) ** .5)
                if r['looks_until_reached']:
                    v = [x[4] for x in rows]
                    m = sum(v) / k
                    worst = max(worst, abs(m - float(r['looks_until_reached'])) / (sum((x - m) ** 2 for x in v) / k / k) ** .5)
        print(n, 'runs of its own with other random numbers: the largest difference from results/outcomes.csv is', round(worst, 2), 'standard errors')
        assert worst < 5
