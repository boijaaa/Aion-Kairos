"""Step real circuits hand by hand and try every choice of B, without run.py. Python 3.10+."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
from collections import Counter
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
W1 = [(a, b) for a in range(4) for b in range(a + 1, 4)]
W2 = [(a, b) for a in range(5) for b in range(a + 1, 5)]
ORDERS = {'this_order': 'ABAJABJJABABABABJABBABAB', 'aion_kairos': 'ABABABJBABABAJABABJ'}


def table(name):
    with (HERE / 'results' / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def gate(u, v, is_or):
    return max(u, v) if is_or else min(u, v)


def outcome(j, x, flip):
    a, b = W1[j // 80]
    c, d = W2[j % 80 // 8]
    t, n = j % 8, list(x)
    g1 = gate(n[a], n[b], t >= 4) ^ flip[0]
    n.append(g1)
    return gate(g1, gate(n[c], n[d], t % 4 >= 2) ^ flip[1], t % 2)


def walk(order, y, choices):
    """returns the symbol at which the outcome first changed (0: never) and whether each J noticed"""
    flip, seen, notices, first, it = [0, 0], [], [], 0, iter(choices)
    for t, o in enumerate(order, 1):
        if o == 'J':
            notices.append(len(set(seen)) > 1)
            continue
        if o == 'A':
            flip = [0, 0]
        else:
            flip[next(it)] ^= 1
        seen.append(y[tuple(flip)])
        first = first or (t if seen[-1] != seen[0] else 0)
    return first, notices


# 1. every situation, from the wiring up
types = {}
for r in table('situations'):
    x = tuple(int(b) for b in format(int(r['input']), '04b'))
    y = {f: outcome(int(r['circuit']), x, f) for f in product((0, 1), repeat=2)}
    assert [y[0, 0], y[1, 0], y[0, 1], y[1, 1]] == [int(r[k]) for k in ('outcome', 'flip_gate1', 'flip_gate2', 'flip_both')]
    assert (r['kind'] == 'double') == (y[0, 0] == y[1, 0] == y[0, 1])
    types.setdefault(r['kind'], Counter())[tuple(y.items())] += 1
# 2. B picks at random: every one of the 2^10 or 2^8 choices
for r in table('orders'):
    if r['b_picks'] != 'random':
        continue
    order, total, changed, noticed, first = ORDERS[r['order']], 0, 0, 0, Counter()
    for y, n in types[r['situation_kind']].items():
        for c in product((0, 1), repeat=order.count('B')):
            f, js = walk(order, dict(y), c)
            total, changed, noticed = total + n, changed + n * (f > 0), noticed + n * js[-1]
            first[f] += n
    assert abs(100 * changed / total - float(r['outcome_changed_pct'])) < 1e-3 and abs(100 * noticed / total - float(r['a_j_noticed_pct'])) < 1e-3
    assert all(abs(100 * first[int(k)] / total - float(v)) < 1e-3 for k, v in (p.split(':') for p in r['first_change_at_symbol_pct'].split()))
# 3. paths, B at random, every choice for two and three paths
for r in table('paths'):
    n = int(r['paths'])
    if r['b_picks'] != 'random' or n > 3:
        continue
    order, lost, noticed = ORDERS[r['order']], 0, 0
    for c in product(range(n), repeat=order.count('B')):
        on, gone, saw, it = [1] * n, False, False, iter(c)
        for o in order:
            if o == 'A':
                on = [1] * n if r['a_restores'] == 'all' else [1] + on[1:]
            elif o == 'B':
                on[next(it)] = 0
                gone |= not any(on)
            else:
                saw = gone
        lost, noticed = lost + gone, noticed + saw
    k = n ** order.count('B')
    assert abs(100 * lost / k - float(r['outcome_lost_pct'])) < 1e-3 and abs(100 * noticed / k - float(r['a_j_noticed_pct'])) < 1e-3
print('All 7,680 situations and every choice of B agree with results/')
