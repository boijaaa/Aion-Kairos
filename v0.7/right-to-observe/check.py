"""Replay results/steps.csv with plain lists. No gcc, engine.c or run.py. Python 3.10+."""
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
G1, G2 = list(combinations(range(4), 2)), list(combinations(range(5), 2))
PARTS = [(set(G1[j // 80]), set(G2[j // 8 % 10]), format(j % 8, '03b')) for j in range(480)]
CONSTANT = {q for q in range(32) if len({a[q] for a in ANS}) == 1}


def edits(i, j):
    a, b = PARTS[i], PARTS[j]
    return len(a[0] - b[0]) + len(a[1] - b[1]) + sum(x != y for x, y in zip(a[2], b[2]))


def play(rule, private, race, emerge, both_kinds, truth, a0, b0, looks, coins):
    truth, head, known, log = ANS[truth], [a0, b0], [{}, {}], []
    who, joined, pending = coins & 1, 0, False
    fits = lambda z: [h for h in range(480) if all(ANS[h][q] == v for q, v in known[z].items())]
    mine = lambda z: range(16 * z, 16 * z + 16)

    def learn(z, q):
        if q not in known[z]:
            known[z][q] = truth[q]
            if ANS[head[z]][q] != truth[q]:
                head[z] = min(fits(z), key=lambda h: (edits(head[z], h), h))
    for t in range(16):
        if pending:         # nobody holds the right after AB
            other = []
            for z in (0, 1):
                places = [q for q in (range(32) if both_kinds else mine(z)) if q not in known[z]]
                other.append(sorted((edits(head[z], h), h) for h in fits(z) if any(ANS[h][q] != ANS[head[z]][q] for q in places)))
            score = [-len(x) for x in other] if race else [x[0][0] if x else 99 for x in other]
            tie = score[0] == score[1]
            who = coins >> (1 + joined) & 1 if tie else int(score[1] < score[0])
            if other[who]:
                head[who] = other[who][0][1]
            log.append(('open', who, int(tie), 0, 0, *head))
            pending = False
        unknown = [q for q in range(32) if q not in known[who]]
        differ = [q for q in unknown if ANS[head[0]][q] != ANS[head[1]][q]]
        ask = [q for q in differ if q in mine(who)] or (differ if both_kinds else [])
        if not ask:
            own = [q for q in unknown if q in mine(who)]
            ask = [q for q in own if q not in CONSTANT] or own or unknown
        q = min(ask, key=lambda q: (q // 16 != who, looks[(who * 2 + q // 16) * 16:][:16].index(q % 16)))
        me, partner = (ANS[head[z]][q] == truth[q] for z in (who, 1 - who))
        result = 2 if me and partner else 0 if me else 1 if partner else 3
        learn(who, q)
        if not private or result < 2:
            learn(1 - who, q)
        log.append(('ask', who, q, truth[q], result, *head))
        if rule >> result & 1:
            who = 1 - who
        if (t == 15 or ANS[head[0]] == ANS[head[1]]) if emerge else t in (5, 11, 15):
            known = [known[0] | known[1], known[0] | known[1]]
            a, b = head
            m = min(a, b) if ANS[a] == ANS[b] else min(fits(0), key=lambda h: (edits(h, a) + edits(h, b), abs(edits(h, a) - edits(h, b)), h))
            head = [m, m]
            joined += 1
            pending = True
            log.append(('ab', 0, 0, 0, 0, m, m))
    return log


def table(name):
    with (HERE / 'results' / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


LOOKS = {r['id']: list(map(int, r['order'].split())) for r in table('looks')}
runs = lines = 0
for (c, i), g in groupby(table('steps'), key=lambda r: (r['rule_private_race_emerge_bothkinds'], r['run'])):
    g = list(g)
    r = g[0]
    saved = [(x['event'], *[int(x[k]) for k in ('who', 'x', 'y', 'z', 'head_a', 'head_b')]) for x in g]
    assert play(*map(int, c.split('-')), *[int(r[k]) for k in ('true_circuit', 'first_a', 'first_b')], LOOKS[r['looks']], int(r['coins'])) == saved, (c, i)
    runs += 1
    lines += len(saved)
print('Replayed', runs, 'runs,', lines, 'lines: all identical')
