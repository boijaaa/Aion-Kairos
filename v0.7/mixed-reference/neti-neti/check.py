"""Work out results/outcomes.csv again in three ways that do not use gcc, engine.c or run.py. Python 3.10+.
1. a formula for searching without reasons  2. new trials with plain lists and other random numbers  3. the seven ways that ../wrong-place worked out with other code"""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
import random
from collections import Counter
from itertools import combinations
from pathlib import Path
from statistics import mean, stdev

HERE = Path(__file__).resolve().parent
ALL = range(480)
GATE1, GATE2 = list(combinations(range(4), 2)), list(combinations(range(5), 2))


def answers(j):
    """0-15: what comes out for each input; 16-31: can flipping one inner gate change that"""
    one, two, kinds = GATE1[j // 80], GATE2[j // 8 % 10], format(j % 8, '03b')
    join = {'0': all, '1': any}

    def out(x, flip):
        z = [b == '1' for b in format(x, '04b')]
        z.append(join[kinds[0]](z[i] for i in one) != (flip == 1))
        return join[kinds[2]]([z[4], join[kinds[1]](z[i] for i in two) != (flip == 2)])
    return tuple([out(x, 0) for x in range(16)] + [out(x, 0) != out(x, 1) or out(x, 0) != out(x, 2) for x in range(16)])


def table(path):
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


ANS = [answers(j) for j in ALL]
SHARE = Counter(ANS)
APART = [[sum(x != y for x, y in zip(a, b)) for b in ANS] for a in ANS]
R = {(r['reasons_for_proposals'], r['reasons_for_found'], r['proposals'], r['target']): {k: float(v) for k, v in list(r.items())[4:]} for r in table(HERE / 'results' / 'outcomes.csv')}
assert len(SHARE) == 264 and len(R) == 42

# the parts add up
for way in {k[:3] for k in R}:
    a, i, o = (R[(*way, w)] for w in ('all', 'inside', 'outside'))
    assert a['trials'] == i['trials'] + o['trials'] == 2_304_000
    for k in ('looks_until_reached', 'reached_in_8_pct', 'reached_in_10_pct'):
        assert abs(a[k] * a['trials'] - i[k] * i['trials'] - o[k] * o['trials']) < .002 * a['trials'], (way, k)

# 1. without reasons and without proposals, a kind shared by s circuits comes before the target's kind (m circuits) with chance s / (s + m)
exact = mean(1 + sum(s / (s + SHARE[t]) for a, s in SHARE.items() if a != t) for t in ANS)
got = R['no proposals', 'no', '', 'all']
assert abs(got['looks_until_reached'] - exact) < 5 * got['looks_standard_error'], (got, exact)
print(f'Search without reasons: {exact:.3f} looks by formula, {got["looks_until_reached"]:.3f} in the table')

# 2. trials of its own
g = random.Random(77)


def propose(kind, members):
    five = [g.choice(members)]
    if kind == 'alike':
        for j in sorted(members, key=lambda j: (APART[five[0]][j], g.random())):
            if len(five) < 5 and all(APART[p][j] for p in five):
                five.append(j)
    while len(five) < 5:
        far = {j: min(APART[p][j] for p in five) for j in members}
        top = max(far.values())
        five.append(g.choice([j for j in members if far[j] == top or kind == 'any' and far[j]]))
    g.shuffle(five)
    return five


def play(target, five, for_proposals, for_found):
    said, seen, looks = {}, set(), 0

    def reject(c, with_reason):
        seen.add(ANS[c])
        if with_reason:
            place = g.choice([q for q in range(32) if ANS[c][q] != ANS[target][q]])
            said[place] = ANS[target][place]
    for c in five:
        looks += 1
        if ANS[c] == ANS[target]:
            return looks
        if for_proposals != 'forgotten':
            reject(c, for_proposals == 'yes')
    while True:
        c = g.choice([j for j in ALL if ANS[j] not in seen and all(ANS[j][q] == v for q, v in said.items())])
        looks += 1
        if ANS[c] == ANS[target]:
            return looks
        reject(c, for_found == 'yes')


for (p, s, kind, where), row in R.items():
    if where != 'all' or s == 'no' and p != 'yes':
        continue
    v = []
    for _ in range(2000):
        centre, target = g.randrange(480), g.randrange(480)
        members = sorted(ALL, key=lambda j: (APART[centre][j], g.random()))[:240]
        v.append(play(target, propose(kind, members) if kind else [], p, s))
    for name, mine, se in (('looks_until_reached', mean(v), stdev(v) / 2000 ** .5), ('reached_in_8_pct', 100 * mean(x <= 8 for x in v), 100 * stdev([x <= 8 for x in v]) / 2000 ** .5)):
        assert abs(mine - row[name]) < 4.5 * se, (p, s, kind, name, mine, se, row[name])
print('2,000 new trials for each of 10 ways agree with the table')

# 3. ../wrong-place worked out seven of these ways with other code. Its way 5 is left out: there the five circuits themselves are remembered
other = {(r['way'][0], r['proposals'], r['target']): r for r in table(HERE.parent / 'wrong-place' / 'results' / 'outcomes.csv') if r['version'] == 'main'}
n = 0
for way, key in (('2', ('no proposals', 'yes')), ('3', ('yes', 'yes')), ('4', ('no', 'no'))):
    for kind in [''] if way == '2' else ['alike', 'any', 'scattered']:
        for where in ('all', 'inside', 'outside'):
            a, b = R[(*key, kind, where)], other[way, kind, where]
            for x, y in (('looks_until_reached', 'looks_until_reached'), ('reached_in_8_pct', 'reached_pct')):
                se = (a[x.replace('until_reached', '').replace('pct', '').rstrip('_') + '_standard_error'] ** 2 + float(b['looks_standard_error' if x[0] == 'l' else 'standard_error']) ** 2) ** .5
                assert abs(a[x] - float(b[y])) < 5 * se + 1e-4, (way, kind, where, x, a[x], b[y], se)
                n += 1
print(n, 'numbers agree with ../wrong-place')
