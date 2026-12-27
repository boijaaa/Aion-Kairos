"""Check results/ with plain Python lists: replay every logged run from its seed, and count the endings again.
Does not use gcc, engine.c, run.py or the tables of v0.6. Python 3.10+."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
import itertools
from pathlib import Path
from statistics import mean, stdev

HERE = Path(__file__).resolve().parent
M64 = (1 << 64) - 1
P4 = list(itertools.combinations(range(4), 2))
P5 = list(itertools.combinations(range(5), 2))
CIRC = [(a, b, k >> 2 & 1, k >> 1 & 1, k & 1) for a in P4 for b in P5 for k in range(8)]    # wires of P, wires of Q, or-gates at P, Q, output
ORDER = 'ABABABBABABAABAB'


def g(u, v, is_or):
    return int(u or v) if is_or else int(u and v)


def out(c, x, flip=None):
    z = [x >> 3 & 1, x >> 2 & 1, x >> 1 & 1, x & 1]
    p = g(z[c[0][0]], z[c[0][1]], c[2])
    if flip == 'P':
        p = 1 - p
    z.append(p)
    q = g(z[c[1][0]], z[c[1][1]], c[3])
    if flip == 'Q':
        q = 1 - q
    return g(p, q, c[4])


ANS = [[out(c, x) for x in range(16)] + [int(out(c, x) != out(c, x, 'P') or out(c, x) != out(c, x, 'Q')) for x in range(16)] for c in CIRC]
FIXED = {q for q in range(32) if len({a[q] for a in ANS}) == 1}


def dist(a, b):
    return 2 - len(set(a[0]) & set(b[0])) + 2 - len(set(a[1]) & set(b[1])) + sum(x != y for x, y in zip(a[2:], b[2:]))


DIST = [[dist(a, b) for b in CIRC] for a in CIRC]
NEXT = [[j for j in range(480) if DIST[i][j] == 1] for i in range(480)]


def mix(x):
    x = (x + 0x9E3779B97F4A7C15) & M64
    x = ((x ^ x >> 30) * 0xBF58476D1CE4E5B9) & M64
    x = ((x ^ x >> 27) * 0x94D049BB133111EB) & M64
    return x ^ x >> 31


class Dice:
    def __init__(self, r):
        self.r = r

    def __call__(self, n):
        self.r = mix(self.r)
        return self.r % n


def trusted(record, mem, now):
    """answers still believed, newest first, until one is too old or no circuit would fit any more"""
    pool, places = list(range(480)), set()
    for t, q, v in sorted(record, reverse=True):
        if mem > 0 and now - t >= mem:
            break
        left = [j for j in pool if ANS[j][q] == v]
        if not left:
            break
        pool, places = left, places | {q}
    return pool, places


def replay(cfg, r, looks):
    """cfg: dict with speed move mem after ab cycles one first; looks[person] = own order of the 16 places"""
    dice = Dice(r)
    w, heads = dice(480), [dice(480), dice(480)]
    if cfg['one']:
        heads[1] = heads[0]
    record, log = [[], []], []                       # entries (time, place, answer), one per place
    everything = []
    for t in range(16 * cfg['cycles']):
        pos = t % 16
        X = 'AB'.index(ORDER[pos])
        own = [q + 16 * X for q in looks[X]]
        pool, places = trusted(record[X], cfg['mem'][X], t)
        agree = ANS[heads[0]] == ANS[heads[1]]
        after = cfg['after']
        if t and agree and after and (after == 3 or (cfg['ab'] and pos in (0, 6, 12))):
            free = [q for q in own if q not in places]
            options = [(DIST[heads[X]][j], j) for j in (range(480) if after == 2 else pool)
                       if DIST[heads[X]][j] > 0 and any(ANS[j][q] != ANS[heads[X]][q] for q in free)]
            if options:
                heads[X] = min(options)[1]
        differ = [q for q in own if ANS[heads[0]][q] != ANS[heads[1]][q]]
        if differ:
            q = differ[0]
        else:
            forgotten = [q for q in own if q not in places]
            if [q for q in forgotten if q not in FIXED]:
                forgotten = [q for q in forgotten if q not in FIXED]
            when = {q: s for s, q, _ in record[X]}
            if forgotten:
                q = forgotten[0] if cfg['first'] else min(forgotten, key=lambda q: when.get(q, -1))
            else:
                q = min((s, q) for s, q, _ in record[X] if q in own)[1]
        v = ANS[w][q]
        everything.append((q, v))
        for z in (0, 1):
            record[z] = [e for e in record[z] if e[1] != q] + [(t, q, v)]
            if ANS[heads[z]][q] != v:
                pool, _ = trusted(record[z], cfg['mem'][z], t)
                heads[z] = min((DIST[heads[z]][j], j) for j in pool)[1]
        fits = any(all(ANS[j][q] == v for q, v in everything) for j in range(480))
        log.append((t, w, X, q, v, heads[0], heads[1], int(fits)))
        if pos in (5, 11, 15):
            if cfg['ab'] in (1, 4):
                m = [float('inf') if x <= 0 else x for x in cfg['mem']]
                z = 0 if m[0] >= m[1] else 1
                if cfg['ab'] == 4 and cfg['mem'][0] != cfg['mem'][1]:
                    z = 1 - z
                a, b = heads
                if ANS[a] == ANS[b]:
                    h = min(a, b)
                else:
                    pool, _ = trusted(record[z], cfg['mem'][z], t)
                    h = min((DIST[j][a] + DIST[j][b], abs(DIST[j][a] - DIST[j][b]), j) for j in pool)[2]
                heads = [h, h]
            elif cfg['ab'] == 2:
                heads[0] = heads[1]
            elif cfg['ab'] == 3:
                heads[1] = heads[0]
            log.append((t, w, -1, 0, 0, heads[0], heads[1], int(fits)))
        if cfg['speed'] and (t + 1) % cfg['speed'] == 0:
            w = dice(480) if cfg['move'] else NEXT[w][dice(13)]
            for z in (0, 1):
                if cfg['mem'][z] < 0:                 # this one's past is rewritten to fit the new world line
                    record[z] = [(s, q, ANS[w][q]) for s, q, _ in record[z]]
                    pool, _ = trusted(record[z], 0, t)
                    if heads[z] not in pool:
                        heads[z] = min((DIST[heads[z]][j], j) for j in pool)[1]
    return log


def rows(name):
    with (HERE / 'results' / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def check_steps():
    looks = {r['id']: [[int(x) for x in r['a_look'].split()], [int(x) for x in r['b_poke'].split()]] for r in rows('looks')}
    runs = lines = 0
    for key, part in itertools.groupby(rows('steps'), key=lambda r: r['run']):
        part = list(part)
        c = {k: int(part[0][k]) for k in 'speed move after ab cycles one first'.split()}
        c['mem'] = (int(part[0]['mem_a']), int(part[0]['mem_b']))
        want = [tuple(int(r[k]) for k in 'second world_line speaker question answer head_a head_b fits'.split()) for r in part]
        assert replay(c, int(part[0]['seed']), looks[part[0]['looks']]) == want, key
        runs, lines = runs + 1, lines + len(want)
    print('replayed', runs, 'runs,', lines, 'lines: identical')


def check_endings():
    """another path = no single inner flip changes the ending"""
    count = {'another_path': [0, 0], 'one_path': [0, 0]}
    fewest = dict.fromkeys(count, 13)
    for j in range(480):
        for x in range(16):
            k = 'one_path' if ANS[j][16 + x] else 'another_path'
            changed = sum(ANS[n][x] != ANS[j][x] for n in NEXT[j])
            count[k][0] += 1
            count[k][1] += changed
            fewest[k] = min(fewest[k], 13 - changed)
            assert all(ANS[j][16 + x] and ANS[n][16 + x] for n in NEXT[j] if ANS[n][x] != ANS[j][x])
    endings = rows('endings')
    assert sorted(r['kind'] for r in endings) == sorted(count)
    for r in endings:
        assert [int(r['situations']), int(r['changed_next_second'])] == count[r['kind']]
        assert int(r['moves']) == 13 * count[r['kind']][0] and int(r['fewest_safe_next_lines_by_kind']) == fewest[r['kind']]
    # number of 13-way paths on which the ending never changed, in whole numbers
    live = [x for x in range(16) if x not in FIXED]
    stay = {'another_path': [0] * 17, 'one_path': [0] * 17}
    n = {'another_path': 0, 'one_path': 0}
    for x in live:
        w = [1] * 480
        for t in range(17):
            for j in range(480):
                k = 'one_path' if ANS[j][16 + x] else 'another_path'
                stay[k][t] += w[j]
                n[k] += t == 0
            w = [sum(w[m] for m in NEXT[j] if ANS[m][x] == ANS[j][x]) for j in range(480)]
    for r in rows('survival'):
        for k in stay:
            t = int(r['second'])
            assert abs(float(r[k + '_pct']) - 100 * stay[k][t] / (n[k] * 13 ** t)) < 1e-3
    print('endings and survival: identical')


def check_lonely():
    """Reconstruct each uncertainty from seed totals or trial frequencies."""
    report, counts, repeats = (rows(k) for k in ('lonely', 'lonely_counts', 'repeat_counts'))
    pairs = {'only_a_remembers', 'both_remember'}
    assert len(report) == 2 and len(counts) == 16
    assert all({r['pair'] for r in table} == pairs for table in (report, counts, repeats))
    for r in report:
        group = [c for c in counts if c['pair'] == r['pair']]
        assert sorted(int(c['seed']) for c in group) == list(range(100, 108))
        rates = []
        for c in group:
            assert int(c['looks_seed']) == int(c['seed']) + 400
            n, a, b, d, h = (int(c[k]) for k in ('trials', 'a_right_total_at_16', 'b_right_total_at_16', 'differed', 'a_correct_when_differed'))
            assert n == 100000 and 0 <= min(a, b) <= max(a, b) <= 32 * n
            assert 0 < d <= 16 * n and 0 <= h <= d
            rates.append([a / n, b / n, 100 * h / d])
        for v, key in zip(zip(*rates), ('a_right_at_16s', 'b_right_at_16s', 'a_right_when_they_differed_pct')):
            se = key[:-4] + '_se_pp' if key.endswith('_pct') else key + '_se'
            assert float(r[key]) == round(mean(v), 4)
            assert float(r[se]) == round(stdev(v) / 8 ** .5, 4)
        hist = [(int(c['asked_again']), int(c['changed']), int(c['trials'])) for c in repeats if c['pair'] == r['pair']]
        assert all(0 <= b <= a <= 16 and m > 0 for a, b, m in hist)
        n = sum(m for a, b, m in hist)
        assert n == 40000
        total = sum(a * m for a, b, m in hist)
        ratio = sum(b * m for a, b, m in hist) / total
        var = sum(m * (a - total / n) ** 2 for a, b, m in hist) / (n - 1)
        error = sum(m * (b - ratio * a) ** 2 for a, b, m in hist) / (n - 1)
        assert float(r['asked_again_of_16']) == round(total / n, 4)
        assert float(r['asked_again_of_16_se']) == round((var / n) ** .5, 6)
        assert float(r['of_these_changed_pct']) == round(100 * ratio, 2)
        assert float(r['of_these_changed_se_pp']) == round(100 * (n * error) ** .5 / total, 4)
    print('lonely: five estimates and standard errors verified for both pairs')


def check_sensitivity():
    """Recompute means and standard errors from raw per-seed counts."""
    conditions = {-1, 0, 1, 2, 4, 8}
    counts = rows('memory_counts')
    report = rows('memory_sensitivity')
    assert len(counts) == len(conditions) * 8
    assert {int(r['b_memory']) for r in counts} == conditions
    assert sorted(int(r['b_memory']) for r in report) == sorted(conditions)
    for r in report:
        group = [c for c in counts if c['b_memory'] == r['b_memory']]
        assert sorted(int(c['seed']) for c in group) == list(range(100, 108))
        rates = []
        for c in group:
            assert int(c['looks_seed']) == int(c['seed']) + 400
            n = int(c['trials'])
            nofit, a, b = (int(c[k]) for k in ('nofit_at_8', 'a_right_total_at_16', 'b_right_total_at_16'))
            assert n == 100000 and 0 <= nofit <= n and 0 <= min(a, b) <= max(a, b) <= 32 * n
            rates.append([100 * nofit / n, a / n, b / n])
        for v, name, se in zip(zip(*rates), ('nofit_at_8_pct', 'a_right_at_16', 'b_right_at_16'), ('nofit_se_pct', 'a_se', 'b_se')):
            assert float(r[name]) == round(mean(v), 4)
            assert float(r[se]) == round(stdev(v) / 8 ** .5, 4)
    # The original two settings also have independently generated time series.
    at8 = next(r for r in rows('noticing') if r['second'] == '8')
    original = {r['pair']: r for r in rows('lonely')}
    for code, name in [('-1', 'only_a_remembers'), ('0', 'both_remember')]:
        r = next(r for r in report if r['b_memory'] == code)
        assert float(r['nofit_at_8_pct']) == float(at8[name + '_pct'])
        for who in 'ab':
            assert float(r[who + '_right_at_16']) == float(original[name][who + '_right_at_16s'])
            assert float(r[who + '_se']) == float(original[name][who + '_right_at_16s_se'])
    print('memory controls: 6 settings, 48 seed totals and original baselines verified')


if __name__ == '__main__':
    check_endings()
    check_lonely()
    check_sensitivity()
    check_steps()
