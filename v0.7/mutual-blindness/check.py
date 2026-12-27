"""Replay results/steps.csv hand by hand with plain lists. No gcc, engine.c, world.c or run.py. Python 3.10+."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
import sys
from itertools import combinations, groupby
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent.parent / 'v0.6' / 'memory'))
from bits import R

ANS = [tuple(r[:32]) for r in R]
GATE1, GATE2 = list(combinations(range(4), 2)), list(combinations(range(5), 2))
PARTS = [(set(GATE1[j // 80]), set(GATE2[j // 8 % 10]), format(j % 8, '03b')) for j in range(480)]
PLACES = {'look': range(16), 'poke': range(16, 32)}
CONSTANT = {q for q in range(32) if len({a[q] for a in ANS}) == 1}


def edits(i, j):
    a, b = PARTS[i], PARTS[j]
    return len(a[0] - b[0]) + len(a[1] - b[1]) + sum(x != y for x, y in zip(a[2], b[2]))


def table(name):
    with (HERE / 'results' / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def play(condition, w, a0, b0, looks):
    ops, after, *rest = condition.split('/')
    sections = ('ABABAB', 'ABABAB' if 'no_reversal' in rest else 'BABABA', 'ABAB')
    joins = {16} if 'ab_only_at_end' in rest else {6, 12, 16}
    truth, head, heard, log = ANS[w], {'A': a0, 'B': b0}, {}, []
    fits = lambda h: all(ANS[h][q] == v for q, v in heard.items())
    t = 0
    for s, section in enumerate(sections):
        for i, x in enumerate(section):
            if ops in ('own', 'free'):
                kind = {'A': 'look', 'B': 'poke'}[x]
            elif s < 2 or ops == 'swap2':
                kind = ('look', 'poke')[i % 2]
            else:
                kind = ('poke', 'look', 'look', 'poke')[i]
            partner = 'poke' if kind == 'look' else 'look'
            split = lambda k: [q for q in PLACES[k] if q not in heard and ANS[head['A']][q] != ANS[head['B']][q]]
            used, why, ask = kind, 'differ', split(kind)
            if not ask and ops == 'free' and split(partner):
                used, ask = partner, split(partner)
            may = {'stay': False, 'reopen_always': t >= 6, 'agree_only': t in (6, 12)}.get(after, t in (6, 12) and t in joins)
            if may and not split('look') and not split('poke'):
                for k in [kind] + [partner] * (ops == 'free'):
                    c = [h for h in range(480) if (after == 'reopen_blind' or fits(h)) and any(q not in heard and ANS[h][q] != ANS[head[x]][q] for q in PLACES[k])]
                    if c:
                        head[x] = min(c, key=lambda h: (edits(head[x], h), h))
                        used, why, ask = k, 'reopen', split(k)
                        break
            if not ask:
                used, why, ask = kind, 'habit', [q for q in PLACES[kind] if q not in heard]
                ask = [q for q in ask if q not in CONSTANT] or ask
            q = min(ask, key=looks[x].index)
            heard[q] = truth[q]
            for z in 'AB':
                if ANS[head[z]][q] != truth[q]:
                    head[z] = min(filter(fits, range(480)), key=lambda h: (edits(head[z], h), h))
            log.append((x, used, why, str(q), str(truth[q]), str(head['A']), str(head['B'])))
            t += 1
        if t in joins:
            a, b = head['A'], head['B']
            m = min(a, b) if ANS[a] == ANS[b] else min(filter(fits, range(480)), key=lambda h: (edits(h, a) + edits(h, b), abs(edits(h, a) - edits(h, b)), h))
            head = {'A': m, 'B': m}
            log.append(('AB', '', '', '', '', str(m), str(m)))
    return log


LOOKS = {r['id']: {x: list(map(int, r[x.lower()].split())) for x in 'AB'} for r in table('looks')}
runs = hands = 0
for (condition, _), g in groupby(table('steps'), key=lambda r: (r['condition'], r['run'])):
    g = list(g)
    saved = [tuple(r[k] for k in ('speaker', 'kind', 'why', 'question', 'answer', 'head_a', 'head_b')) for r in g]
    r = g[0]
    assert play(condition, int(r['true_circuit']), int(r['first_a']), int(r['first_b']), LOOKS[r['looks']]) == saved, (condition, r['run'])
    runs += 1
    hands += len(saved)
print('Replayed', runs, 'runs,', hands, 'steps: all identical')
