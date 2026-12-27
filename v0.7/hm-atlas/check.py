"""Replay results/runs.csv in plain Python, looking at every circuit one by one.
Does not use gcc, engine.c, run.py or the tables of v0.6. Python 3.10+."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
from itertools import combinations, groupby, permutations
from pathlib import Path

HERE = Path(__file__).resolve().parent
M64 = 2 ** 64 - 1


class Dice:
    def __init__(self, s):
        self.s = s & M64

    def __call__(self):
        self.s = x = (self.s + 0x9E3779B97F4A7C15) & M64
        x = (x ^ x >> 30) * 0xBF58476D1CE4E5B9 & M64
        x = (x ^ x >> 27) * 0x94D049BB133111EB & M64
        return ((x ^ x >> 31) >> 11) * 2.0 ** -53


def table(ni):
    """circuits and their answers: kind 0 the output, 1 would flipping the first inner gate change it, 2 the second"""
    parts = [(a, b, x, y, z) for a in combinations(range(ni), 2) for b in combinations(range(ni + 1), 2) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
    gate = lambda s, t, either: s | t if either else s & t

    def end(c, x, flip):
        v = [x >> (ni - 1 - i) & 1 for i in range(ni)]
        v.append(gate(v[c[0][0]], v[c[0][1]], c[2]) ^ (flip == 1))
        return gate(v[ni], gate(v[c[1][0]], v[c[1][1]], c[3]) ^ (flip == 2), c[4])
    ans = []
    for c in parts:
        o = [[end(c, x, f) for x in range(2 ** ni)] for f in range(3)]
        ans.append([o[0], [int(a != b) for a, b in zip(o[0], o[1])], [int(a != b) for a, b in zip(o[0], o[2])]])
    return parts, ans


WORLD = {}


def world(ni):
    if ni not in WORLD:
        parts, ans = table(ni)
        far = lambda a, b: 4 - len(set(a[0]) & set(b[0])) - len(set(a[1]) & set(b[1])) + sum(p != q for p, q in zip(a[2:], b[2:]))
        d = [[far(a, b) for b in parts] for a in parts]
        fixed = {(k, x) for k in range(3) for x in range(2 ** ni) if len({a[k][x] for a in ans}) == 1}
        WORLD[ni] = ans, d, [[j for j, y in enumerate(r) if y == 1] for r in d], fixed
    return WORLD[ni]


def play(ni, facts, plan, call, all_, nall, when, hear, count, order, start, right, odd, seed):
    ans, dist, near, fixed = world(ni)
    u, X, people = Dice(seed), 2 ** ni, range(12)
    for _ in range(3):
        u()

    def shuffled(items):
        items = list(items)
        for i in range(len(items) - 1, 0, -1):
            j = int(u() * (i + 1))
            items[i], items[j] = items[j], items[i]
        return items
    looks = [shuffled(range(X)) for _ in people]
    known = [{} for _ in people]                                   # (kind, place) -> answer heard
    if facts:
        truth = [[int(u() < .5) for _ in range(X)] for _ in range(3)]
        mind = [[[0] * X for _ in range(3)] for _ in people]
        for g in range(4):
            for k in range(3):
                for x in range(X):
                    h = u() < right
                    for i in range(3):
                        mind[g * 3 + i][k][x] = truth[k][x] if h != (u() < odd) else 1 - truth[k][x]
        true_circuit = 0
    else:
        true_circuit = int(u() * len(ans))
        truth, head = ans[true_circuit], []
        for g in range(4):
            h = int(u() * len(ans))
            for i in range(3):
                q = int(u() * len(ans)) if start < 0 else h
                for _ in range(max(start, 0)):
                    q = near[q][int(u() * len(near[q]))]
                head.append(q)
    says = (lambda p, k, x: mind[p][k][x]) if facts else (lambda p, k, x: ans[head[p]][k][x])
    fits = lambda c, facts_: all(ans[c][k][x] == v for (k, x), v in facts_.items())

    def closest(c, facts_):
        return min((dist[c][j], j) for j in range(len(ans)) if fits(j, facts_))[1]

    def tell(p, k, x):
        if (k, x) in known[p]:
            return
        known[p][k, x] = truth[k][x]
        if facts:
            mind[p][k][x] = truth[k][x]
        elif says(p, k, x) != truth[k][x]:
            head[p] = closest(head[p], known[p])
    log = []

    def note(*row):
        wrong = [sum(mind[p][k][x] != truth[k][x] for k in range(3) for x in range(X)) for p in people] if facts else head
        log.append((*row, *wrong))
    note(3, true_circuit, 0, 0, 0)
    for sec in range(3):
        t = plan[sec]
        if t == 'R':
            units = [[g * 3 + i for i in range(3)] for g in range(4)]
        elif t == 'C':
            units = [[g * 3 + c for g in range(4)] for c in order]
        elif t == 'D':
            while True:
                rows = [shuffled(range(3)) for _ in range(4)]
                units = [[g * 3 + rows[g][n] for g in range(4)] for n in range(3)]
                if all(len({p % 3 for p in un}) == 3 for un in units):
                    break
        elif t == 'T':
            while True:
                q = [shuffled(range(4)) for _ in range(3)]
                units = [[q[k][n] * 3 + k for k in range(3)] for n in range(4)]
                if all(len({p // 3 for p in un}) == 3 for un in units):
                    break
        else:
            size, p = (4 if t == 'Z' else 3), shuffled(people)
            units = [p[i:i + size] for i in range(0, 12, size)]
        for un in units:
            if call[sec]:
                pooled = {}
                for p in un:
                    pooled.update(known[p])
                if facts:
                    for k in range(3):
                        for x in range(X):
                            yes = sum(mind[p][k][x] for p in un)
                            if call[sec] == 1 and (k, x) in pooled:
                                v = pooled[k, x]
                            else:
                                v = int(2 * yes > len(un) or (2 * yes == len(un) and u() < .5))
                            for p in un:
                                if call[sec] == 1 or (k, x) not in known[p]:
                                    mind[p][k][x] = v
                else:
                    pool = [c for c in range(len(ans)) if call[sec] == 2 or fits(c, pooled)]
                    mid = min((sum(dist[head[p]][c] for p in un), max(dist[head[p]][c] for p in un), c) for c in pool)[2]
                    for p in un:
                        head[p] = mid if call[sec] == 1 else closest(mid, known[p])
                if call[sec] == 1:
                    for p in un:
                        known[p] = dict(pooled)
                note(1, un[0], len(un), int(call[sec] == 2), 0)
            for me in un:
                k = me % 3
                for _ in range(count[sec][me]):
                    open_ = [x for x in looks[me] if (k, x) not in known[me] and (facts or (k, x) not in fixed)]
                    split = [x for x in open_ if any(says(p, k, x) != says(me, k, x) for p in un)]
                    if not open_:
                        note(0, me, -1, -1, -1)
                        continue
                    x = (split or open_)[0]
                    for p in (people if hear else un):
                        tell(p, k, x)
                    note(0, me, k, x, truth[k][x])
        if all_ and when >> sec & 1:
            used = set()
            for _ in range(nall):
                best, place, ties, major = 0, None, 0, 0
                for k in range(3):
                    for x in range(X):
                        if (k, x) in used:
                            continue
                        yes = sum(says(p, k, x) for p in people)
                        m = min(yes, 12 - yes)
                        if m > best:
                            best, place, ties, take = m, (k, x), 1, True
                        elif m and m == best:
                            ties += 1
                            take = u() * ties < 1
                        else:
                            take = False
                        if take:
                            place, major = (k, x), int(2 * yes > 12 or (2 * yes == 12 and u() < .5))
                if all_ == 1 and place is None:
                    for k in range(3):
                        for x in range(X):
                            if (facts or (k, x) not in fixed) and any((k, x) not in known[p] for p in people):
                                ties += 1
                                if u() * ties < 1:
                                    place = (k, x)
                if place is None:
                    note(2, -1, -1, -1, -1)
                    continue
                used.add(place)
                if all_ == 1:
                    for p in people:
                        tell(p, *place)
                    major = truth[place[0]][place[1]]
                else:
                    for p in people:
                        if says(p, *place) != major and place not in known[p]:
                            if facts:
                                mind[p][place[0]][place[1]] = major
                            else:
                                more = {**known[p], place: major}
                                if any(fits(c, more) for c in range(len(ans))):
                                    head[p] = closest(head[p], more)
                note(2, best, *place, major)
    return log


SONG = [[4, 2, 2, 4, 2, 3, 4, 2, 2, 3, 2, 3], [4, 2, 2, 4, 2, 2, 3, 2, 2, 2, 2, 2], [2] * 12]
EVEN = [[3] * 12, [2] * 12, [2] * 12]


def settings(r):
    return dict(ni=int(r['inputs']), facts=int(r['facts']), plan=r['plan'], call=[int(x) for x in r['calls']], all_=int(r['all_call']), nall=7, when=int(r['when']), hear=int(r['all_hear']),
                count=SONG if r['solos'] == 'song' else EVEN, order=[int(x) for x in r['column_order']], start=int(r['start']), right=.7, odd=.1, seed=int(r['seed']))


def check_solos():
    """Check the budgets and count available questions when everyone hears each answer."""
    with (HERE / 'results' / 'outcomes.csv').open(encoding='utf-8', newline='') as f:
        outcomes = list(csv.DictReader(f))
    with (HERE / 'results' / 'column_orders.csv').open(encoding='utf-8', newline='') as f:
        orders = list(csv.DictReader(f))
    plans = {'CRR', 'RCR', 'RRC', 'RRR', 'RRD', 'RRT', 'CCC'}
    settings_seen = {r['setting'] for r in outcomes}
    assert len(settings_seen) == 26 and {'facts96_all_hear', 'circuits48_all_hear'} <= settings_seen
    assert len(outcomes) == len(plans) * len(settings_seen)
    assert {(r['setting'], r['sections']) for r in outcomes} == {(s, p) for s in settings_seen for p in plans}
    names = ('facts96_all_hear', 'circuits48_unit_hears')
    assert len(orders) == 12 and {(r['setting'], r['columns']) for r in orders} == {
        (s, ' '.join(p)) for s in names for p in permutations(('ADGJ', 'BEHK', 'CFIL'))}

    fixed = world(4)[3]
    available = {'facts96_all_hear': [32] * 3, 'circuits48_all_hear': [sum((k, x) not in fixed for x in range(16)) for k in range(3)]}
    for r in outcomes + orders:
        name = r['setting']
        schedule = EVEN if name.endswith('_equal_solos') else SONG
        slots = [sum(sum(section[k::3]) for section in schedule) for k in range(3)]
        idle, asked = float(r['idle_per_run']), float(r['solo_questions_per_run'])
        assert int(r['solo_slots_per_run']) == sum(slots)
        assert min(idle, asked) >= 0 and abs(idle + asked - sum(slots)) < 1e-10
        if name in available:
            assert asked == sum(min(n, m) for n, m in zip(slots, available[name]))
    print('solo slots, unused slots and questions verified for', len(outcomes) + len(orders), 'rows')


if __name__ == '__main__':
    check_solos()
    runs = steps = 0
    with (HERE / 'results' / 'runs.csv').open(encoding='utf-8', newline='') as f:
        for _, part in groupby(csv.DictReader(f), key=lambda r: r['run']):
            part = list(part)
            want = [tuple(int(x) for x in r['step'].split()) for r in part]
            assert play(**settings(part[0])) == want, settings(part[0])
            runs, steps = runs + 1, steps + len(want)
    print('replayed', runs, 'runs,', steps, 'steps: identical')
