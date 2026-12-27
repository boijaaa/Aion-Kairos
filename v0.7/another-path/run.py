"""Another Path: the same outcome kept by a hidden second path. Exact probabilities, no random numbers.
Python 3.10+, standard library only. Rewrites results/ (about 20 seconds).
    python run.py"""
import csv
import sys
from collections import Counter, defaultdict
from fractions import Fraction as F
from itertools import combinations, product
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent.parent / 'v0.6' / 'memory'))
from bits import gates
SECT = ['ABAJ', 'ABJJ', 'ABABAB', 'ABJ', 'ABBABAB']; ORDER = ''.join(SECT); AK = 'ABABABJBABABAJABABJ'
W1, W2 = list(combinations(range(4), 2)), list(combinations(range(5), 2)); X = list(product((0, 1), repeat=4))
def out(j, x, K):                                   # K: set of flipped inner gates, 1 and 2
    a, b = W1[j // 80]; c, d = W2[j // 8 % 10]; op = lambda u, v, m: (u | v) if j & m else (u & v)
    p = op(x[a], x[b], 4) ^ (1 in K); z = x + (p,); q = op(z[c], z[d], 2) ^ (2 in K); return op(p, q, 1)
Y = {(j, i): tuple(out(j, x, K) for K in ((), (1,), (2,), (1, 2))) for j in range(480) for i, x in enumerate(X)}
assert all(Y[j, i][k] == gates(j, x, k) for j in range(480) for i, x in enumerate(X) for k in (0, 1, 2))
def kind(y): return 'single' if y[1] != y[0] or y[2] != y[0] else 'double' if y[3] != y[0] else 'never'
def pick(policy, run, tries):                       # which gate B flips: {gate: probability}
    if policy == 'random': return {0: F(1, 2), 1: F(1, 2)}
    c = [g for g in (0, 1) if g not in run] or [0, 1]; m = min(tries[g] for g in c); c = [g for g in c if tries[g] == m]; return {g: F(1, len(c)) for g in c}
def circuit(order, y, policy):
    """exact probabilities. y: outcome with nothing, gate 1, gate 2, both flipped. returns (first break at hand..), J verdicts, P(broken), P(seen by a J), P(ends broken)"""
    dist = {(0, (), (0, 0), 0): F(1)}; first = defaultdict(F); fails = []; seen = F(0)
    for t, o in enumerate(order):
        new = defaultdict(F)
        for (K, run, tr, br), p in dist.items():
            if o == 'J': new[K, run, tr, br] += p; continue
            if o == 'A': new[0, (), tr, br] += p; continue
            for g, w in pick(policy, run, tr).items():
                k = K ^ (1 << g); b = y[k] != y[0]; first[t] += p * w * (b and not br)
                new[k, tuple(sorted({*run, g})), tuple(v + (i == g) for i, v in enumerate(tr)), int(br or b)] += p * w
        dist = new
        if o == 'J': seen = sum(p for s, p in dist.items() if s[3]); fails.append(seen)
    return dict(first), fails, sum(p for s, p in dist.items() if s[3]), seen, sum(p for s, p in dist.items() if y[s[0]] != y[0])
def paths(order, n, restore, policy):
    """n causes, each enough on its own. exact P(outcome lost at least once), P(a J saw it)"""
    dist = {((1,) * n, (0,) * n, 0): F(1)}; seen = F(0)
    for o in order:
        new = defaultdict(F)
        for (on, tr, br), p in dist.items():
            if o == 'J': new[on, tr, br] += p; continue
            if o == 'A': new[(1,) * n if restore == 'all' else (1,) + on[1:], tr, br] += p; continue
            c = list(range(n)) if policy == 'random' else [i for i in range(n) if on[i]]
            if policy == 'acting': c = c[:1]
            if policy == 'untried' and c: m = min(tr[i] for i in c); c = [i for i in c if tr[i] == m]
            if not c: new[on, tr, 1] += p; continue
            for g in c:
                k = tuple(0 if i == g else v for i, v in enumerate(on)); new[k, tuple(v + (i == g) for i, v in enumerate(tr)), int(br or not any(k))] += p / len(c)
        dist = new
        if o == 'J': seen = sum(p for s, p in dist.items() if s[2])
    return sum(p for s, p in dist.items() if s[2]), seen
def arrangements(sections):
    """all orders with the same section lengths, the same numbers of A and B in each section and the same J"""
    res = ['']
    for s in sections:
        h = s.rstrip('J')
        res = [r + ''.join('B' if i in c else 'A' for i in range(len(h))) + s[len(h):] for r in res for c in map(set, combinations(range(len(h)), h.count('B')))]
    return res


def pc(x):
    return round(100 * float(x), 4)


def save(name, columns, rows):
    with (HERE / 'results' / (name + '.csv')).open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns.split())
        w.writerows(rows)


def main():
    (HERE / 'results').mkdir(exist_ok=True)
    save('situations', 'circuit input outcome flip_gate1 flip_gate2 flip_both kind', [[j, i, *y, kind(y)] for (j, i), y in Y.items()])
    rows = []
    for name, ks in (('outcome_only', (0,)), ('each_single_flip', (0, 1, 2)), ('double_flip_too', (0, 1, 2, 3))):
        c = Counter(tuple(Y[j, i][k] for i in range(16) for k in ks) for j in range(480))
        rows.append([name, len(c), max(c.values())])
    save('classes', 'seen classes largest_class', rows)
    rows = []
    for name, order in (('this_order', ORDER), ('aion_kairos', AK)):
        for policy in ('untried', 'random'):
            for k in ('single', 'double'):
                T = Counter(v for v in Y.values() if kind(v) == k)
                n, first, js, broken, seen = sum(T.values()), defaultdict(F), [F(0)] * order.count('J'), F(0), F(0)
                for v, c in T.items():
                    a, b, d, e, _ = circuit(order, v, policy)
                    for t, p in a.items():
                        first[t] += p * c / n
                    js, broken, seen = [x + p * c / n for x, p in zip(js, b)], broken + d * c / n, seen + e * c / n
                rows.append([name, policy, k, n, pc(broken), pc(seen), ' '.join(str(pc(x)) for x in js), ' '.join(f'{t + 1}:{pc(p)}' for t, p in sorted(first.items()) if p)])
    save('orders', 'order b_picks situation_kind situations outcome_changed_pct a_j_noticed_pct each_j_noticed_pct first_change_at_symbol_pct', rows)
    save('paths', 'order a_restores b_picks paths outcome_lost_pct a_j_noticed_pct',
         [[name, restore, policy, n, *map(pc, paths(order, n, restore, policy))] for name, order in (('this_order', ORDER), ('aion_kairos', AK))
          for restore in ('all', 'main') for policy in ('untried', 'random', 'acting') for n in range(1, 7)])
    rows = []
    for name, sections in (('this_order', SECT), ('aion_kairos', ['ABABABJ', 'BABABAJ', 'ABABJ'])):
        for x in arrangements(sections):
            _, _, broken, seen, _ = circuit(x, (0, 0, 0, 1), 'untried')
            rows.append([name, x, pc(broken), pc(seen)])
        r = [x for x in rows if x[0] == name]
        print(name, len(r), 'arrangements: changed but never noticed', sum(x[2] > 0 and x[3] == 0 for x in r), 'never changed', sum(x[2] == 0 for x in r))
    save('arrangements', 'like order outcome_changed_pct a_j_noticed_pct', rows)


if __name__ == '__main__':
    main()
