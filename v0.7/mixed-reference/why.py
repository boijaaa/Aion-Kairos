"""Why changing the making helps once a conspicuous fitting place is told: how often is the next circuit still possible?
If the target were circuit j, the places told after the five proposals would have to be the most conspicuous ones that fit j.
Uses the plain-Python tables of check.py. Rewrites results/why.csv.
    python why.py"""
import csv
import random
import sys
from pathlib import Path
from statistics import mean, stdev

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import ANS, APART, COMMON, EDITS, EVERY, TELLING

HERE = Path(__file__).resolve().parent
WAYS = ('any', 'making least like', 'making most like', 'answers least like', 'answers most like')


def conspicuous(proposal, target, told):
    fit = [q for q in TELLING if ANS[proposal][q] == ANS[target][q]]
    fit = [q for q in fit if q not in told] or fit
    few = min(COMMON[q][ANS[target][q]] for q in fit)
    return [q for q in fit if COMMON[q][ANS[target][q]] == few]


def possible(j, five, told):
    return all(q in conspicuous(p, j, told[:i]) for i, (p, q) in enumerate(zip(five, told)))


def main(n=2500):
    rng, got = random.Random(78), {k: {w: [] for w in WAYS} for k in ('alike', 'scattered')}
    for _ in range(n):
        target, centre = rng.randrange(480), rng.randrange(480)
        members = sorted(EVERY, key=lambda j: (APART[centre][j], rng.random()))[:240]
        first = rng.choice(members)
        for kind, out in got.items():
            five = [first]
            while len(five) < 5:
                rest = [j for j in members if ANS[j] not in {ANS[c] for c in five}]
                five.append(min(rest, key=lambda j: (APART[first][j] if kind == 'alike' else -min(APART[c][j] for c in five), rng.random())))
            rng.shuffle(five)
            if any(ANS[j] == ANS[target] for j in five):
                continue
            told = []
            for p in five:
                told.append(rng.choice(conspicuous(p, target, told)))
            fits = [j for j in EVERY if ANS[j] not in {ANS[p] for p in five} and all(ANS[j][q] == ANS[target][q] for q in told)]
            can = {j: possible(j, five, told) for j in fits}
            assert can[target]
            out['any'].append(mean(can.values()))
            for name, apart in (('making', EDITS), ('answers', APART)):
                total = {j: sum(apart[p][j] for p in five) for j in fits}
                for end, pick in (('least like', max), ('most like', min)):
                    out[f'{name} {end}'].append(mean(can[j] for j in fits if total[j] == pick(total.values())))
    with (HERE / 'results' / 'why.csv').open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['proposals', 'next', 'searches', 'still_possible_pct', 'standard_error'])
        w.writerows([k, x, len(v), round(100 * mean(v), 2), round(100 * stdev(v) / len(v) ** .5, 2)] for k, out in got.items() for x, v in out.items())


if __name__ == '__main__':
    main()
