"""Replay results/runs.csv in plain Python with exact fractions, every rule checked one by one.
Does not use gcc, engine.c, run.py or the tables of v0.6. Python 3.10+; about a minute."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
from collections import Counter
from fractions import Fraction as Fr
from itertools import combinations, groupby
from pathlib import Path

HERE = Path(__file__).resolve().parent
M64 = 2 ** 64 - 1
P4, P5 = list(combinations(range(4), 2)), list(combinations(range(5), 2))
PARTS = [(a, b, x, y, z) for a in P4 for b in P5 for x in (0, 1) for y in (0, 1) for z in (0, 1)]


def ending(c, x, flip=None):
    v = [x >> 3 & 1, x >> 2 & 1, x >> 1 & 1, x & 1]
    gate = lambda s, t, either: s | t if either else s & t
    p = gate(v[c[0][0]], v[c[0][1]], c[2]) ^ (flip == 'first')
    q = gate(*[(v + [p])[i] for i in c[1]], c[3]) ^ (flip == 'second')
    return gate(p, q, c[4])


ANS = [[ending(c, x) for x in range(16)] + [int(any(ending(c, x, f) != ending(c, x) for f in ('first', 'second'))) for x in range(16)] for c in PARTS]


def step(a, b):
    """the part that differs when b is one change away from a, else None"""
    moved = [2 - len(set(a[0]) & set(b[0])), 2 - len(set(a[1]) & set(b[1]))] + [int(a[i] != b[i]) for i in (2, 3, 4)]
    return moved.index(1) if sum(moved) == 1 else None


NEXT = [[(j, step(a, b)) for j, b in enumerate(PARTS) if step(a, b) is not None] for a in PARTS]


def all_rules():
    places = [q for q in range(32) if len({a[q] for a in ANS}) == 2]
    wishes = [(q, v) for q in places for v in (0, 1)]
    ok = {w: frozenset(j for j in range(480) if ANS[j][w[0]] == w[1]) for w in wishes}
    rules, known = [], set()
    for size in range(4):
        for ws in combinations(wishes, size):
            if len({q for q, _ in ws}) < size:
                continue
            s = frozenset(range(480)).intersection(*[ok[w] for w in ws])
            if len(s) < 24 or s in known:
                continue
            known.add(s)
            rules.append((size, s))
    return rules


RULES = all_rules()
FIRST = [next(i for i, r in enumerate(RULES) if r[0] == s) for s in range(4)] + [len(RULES)]
WAYS = [(n, back) for n in range(4) for back in (False, True)]         # habit length, refuses going back


class Dice:
    def __init__(self, s):
        self.s = s & M64

    def __call__(self):
        self.s = x = (self.s + 0x9E3779B97F4A7C15) & M64
        x = (x ^ x >> 30) * 0xBF58476D1CE4E5B9 & M64
        x = (x ^ x >> 27) * 0x94D049BB133111EB & M64
        return ((x ^ x >> 31) >> 11) * 2.0 ** -53


def fine(rule, state, way, seen, ways):
    """would an A with this rule accept this next state?"""
    r, (n, back) = rule
    return state in RULES[r][1] and way not in ways[len(ways) - min(n, len(ways)):] and not (back and state in seen)


def play(k, pick, keep, wide, kind, steps, cap, seed):
    u = Dice(seed)
    for _ in range(3):
        u()
    truth = (0, WAYS[0])
    if kind == 0:
        s = 1 + int(u() * 3)
        truth = (FIRST[s] + int(u() * (FIRST[s + 1] - FIRST[s])), WAYS[0])
    if kind == 1:
        truth = (0, WAYS[(1 + int(u() * 3)) * 2 + 1])
    while True:
        s = int(u() * 480)
        if s in RULES[truth[0]][1] and any(j in RULES[truth[0]][1] for j, _ in NEXT[s]):
            break
    path, ways, seen, log = [s], [], {s}, []
    weight = [Fr(1, 4 * (FIRST[z + 1] - FIRST[z])) for z, _ in RULES]
    everything = [(r, w) for r in range(len(RULES)) for w in (WAYS if wide else WAYS[:1])]
    left = [h for h in everything if s in RULES[h[0]][1]]

    def chance(state, way):
        total = sum(weight[r] for r, _ in left)
        return sum(weight[h[0]] for h in left if fine(h, state, way, seen, ways)) / total if total else Fr(0)

    def learn(state, way, verdict):
        return [h for h in left if fine(h, state, way, seen, ways) == verdict]
    for t in range(steps):
        while True:
            good = [fine(truth, j, w, seen, ways) for j, w in NEXT[s]]
            if any(good) or len(path) == 1:
                break
            path.pop()
            s = path[-1]
            if ways:
                ways.pop()
        order = list(range(13))
        while True:
            for i in range(k):
                x = i + int(u() * (13 - i))
                order[i], order[x] = order[x], order[i]
            offer = order[:k]
            if any(good[i] for i in offer) or not any(good):
                break
        tries = 0
        while True:
            p = [chance(*NEXT[s][i]) for i in offer] if pick else []
            if pick == 0:
                q = int(u() * len(offer))
            else:
                doubt = [min(x, 1 - x) for x in p]
                score = doubt if pick == 2 and max(doubt) > 0 else p
                q, best, ties = 0, None, 0
                for i, x in enumerate(score):
                    if best is None or x > best:
                        q, best, ties = i, x, 1
                    elif x == best:
                        ties += 1
                        if u() * ties < 1:
                            q = i
            i = offer[q]
            (j, w), v, tries = NEXT[s][i], good[i], tries + 1
            log.append((t, s, j, int(v), len(offer), truth[0], WAYS.index(truth[1]), len({h[0] for h in left})))
            if v or keep:
                left = learn(j, w, v)
                if not left:                    # contradicted: start over with this verdict alone
                    left = everything
                    left = learn(j, w, v)
            if v:
                ways.append(w)
                path.append(j)
                seen.add(j)
                s = j
                break
            if keep:
                offer[q] = offer[-1]
                offer.pop()
            if tries >= cap:
                return log
    return log


def table(name):
    with (HERE / 'results' / (name + '.csv')).open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def check_windows(outcomes):
    rows = table('first_try_windows')
    expected = {'polishes': 99.33, 'probes': 99.35, 'polishes_200_steps': 99.98,
                'probes_200_steps': 100.0, 'polishes_wiped': 98.62}
    assert len(rows) == len(expected) * 4 * 10
    for name, rate in expected.items():
        r = outcomes[name]
        target = 200 if name.endswith('_200_steps') else 40
        assert int(r['acceptances']) == target
        part = [x for x in rows if x['setting'] == name]
        times = range(target - 9, target + 1)
        assert sorted((int(x['seed']), int(x['acceptance'])) for x in part) == [
            (seed, t) for seed in range(11, 15) for t in times]
        for x in part:
            finished, tried = int(x['completed_runs']), int(x['attempted'])
            assert int(x['target']) == target and 4 * int(x['runs']) == int(r['runs'])
            assert 0 <= finished <= tried <= int(x['runs'])
            assert 0 <= int(x['completed_first_try_accepted']) <= finished
            assert 0 <= int(x['first_try_accepted']) - int(x['completed_first_try_accepted']) <= tried - finished
        for seed in range(11, 15):
            by_seed = sorted((x for x in part if int(x['seed']) == seed), key=lambda x: int(x['acceptance']))
            assert len({x['completed_runs'] for x in by_seed}) == 1
            assert all(int(a['attempted']) >= int(b['attempted']) >= int(a['first_try_accepted'])
                       for a, b in zip(by_seed, by_seed[1:]))
        attempted = sum(int(x['attempted']) for x in part)
        hits = sum(int(x['first_try_accepted']) for x in part)
        finished_slots = sum(int(x['completed_runs']) for x in part)
        finished_hits = sum(int(x['completed_first_try_accepted']) for x in part)
        assert finished_slots == 10 * int(r['completed_runs'])
        assert round(100 * hits / attempted, 2) == rate == float(r['first_try_accepted_last10_pct'])
        assert round(100 * finished_hits / finished_slots, 2) == float(r['first_try_accepted_last10_completed_pct'])
        if name == 'polishes_wiped':
            assert (hits, attempted, finished_hits, finished_slots) == (4862, 4930, 4584, 4590)
            assert float(r['stuck_pct']) == 77.05
            assert float(r['would_refuse_but_b_says_yes_pct']) == 100
            assert float(r['rules_possible']) == round(217513 / 459, 2)
            assert float(r['refusals_completed']) == round(65 / 459, 3)
    print('Checked first choices at acceptances 31-40 and 191-200 for both policies')


def check_endpoints(outcomes):
    for name, r in outcomes.items():
        runs, finished = int(r['runs']), int(r['completed_runs'])
        assert 0 <= finished <= runs and round(100 * (runs - finished) / runs, 2) == float(r['stuck_pct'])
        if name != 'polishes_wiped':
            assert runs == finished
            assert r['first_try_accepted_last10_pct'] == r['first_try_accepted_last10_completed_pct']
            assert r['refusals'] == r['refusals_completed']
        for field in ('rules_possible', 'contradicted_pct'):
            assert (r[field] == '') == name.endswith('_soft'), (name, field)
        for field in ('recovered_pct', 'recovered_se'):
            assert (r[field] == '') == (r['rule_of_a'] == 'either_of_two'), (name, field)
    assert [float(outcomes[k]['recovered_pct']) for k in ('polishes', 'probes')] == [1.3, 61.575]
    print('Checked completed runs, available metrics and recovery rates')


def check_outside(outcomes):
    # The OR generator samples two distinct questions. Compare their union over
    # all 480 states with each rule, including the rule that accepts everything.
    sizes = {states: size for size, states in RULES}
    literals = [states for size, states in RULES if size == 1]
    assert len(sizes) == 17716 and len(literals) == 60
    expected = {}
    for seed in range(11, 15):
        counts = Counter()
        for i in range(500):
            rand = Dice(seed * 1000003 + i * 7919)
            for _ in range(3):
                rand()
            while True:
                a, b = int(rand() * len(literals)), int(rand() * len(literals))
                if a // 2 != b // 2:
                    break
            counts[sizes.get(literals[a] | literals[b], -1)] += 1
        expected[seed] = counts
    rows = table('outside')
    assert len(rows) == 8
    for name, detected in [('polishes_outside', 263), ('probes_outside', 836)]:
        part = [x for x in rows if x['setting'] == name]
        assert sorted(int(x['seed']) for x in part) == sorted(expected)
        for x in part:
            counts = expected[int(x['seed'])]
            assert int(x['runs']) == sum(counts.values()) == 500
            assert all(int(x[f'equivalent_size_{k}']) == counts[k] for k in range(4))
            assert int(x['outside_runs']) == counts[-1]
            n = int(x['outside_contradicted'])
            assert 0 <= n <= counts[-1] and n == int(x['contradicted'])
            assert round(100 * n / counts[-1], 4) == float(x['outside_contradicted_pct'])
            assert round(100 * n / 500, 4) == float(x['contradicted_pct'])
        assert sum(int(x['outside_runs']) for x in part) == 1871
        assert sum(int(x['outside_contradicted']) for x in part) == detected
        assert int(outcomes[name]['runs']) == 2000
        assert 100 * detected / 2000 == float(outcomes[name]['contradicted_pct'])
        print(name, 'all OR / outside dictionary:', detected, '/ 2000,', detected, '/ 1871')


if __name__ == '__main__':
    outcomes = {r['setting']: r for r in table('outcomes')}
    check_windows(outcomes)
    check_endpoints(outcomes)
    check_outside(outcomes)
    runs = choices = 0
    with (HERE / 'results' / 'runs.csv').open(encoding='utf-8', newline='') as f:
        for _, part in groupby(csv.DictReader(f), key=lambda r: r['run']):
            part = list(part)
            settings = {k: int(part[0][k]) for k in 'k pick keep wide kind steps cap seed'.split()}
            want = [tuple(int(r[k]) for k in 'step state chosen accepted options_left true_rule true_way_rule rules_possible'.split()) for r in part]
            assert play(**settings) == want, settings
            runs, choices = runs + 1, choices + len(want)
    print('replayed', runs, 'runs,', choices, 'choices: identical')
