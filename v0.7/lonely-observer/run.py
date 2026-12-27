"""Lonely Observer: the same speaking order, but the world line (the true circuit) moves every second.
Python 3.10+ standard library and gcc with OpenMP. Rewrites results/.
    python run.py"""
import csv
import ctypes as ct
import random
import subprocess
import tempfile
from collections import Counter
from functools import lru_cache
from pathlib import Path
from statistics import mean, stdev

HERE = Path(__file__).resolve().parent
OUT = HERE / 'results'
GAPS = [1, 2, 4, 8, 16, 0]                 # the world line moves every so many seconds, 0 = never
HANDS = [i for i in range(19) if i not in (6, 13, 18)]      # the other three positions are the ABs
AFTER = {'stay': 0, 'reopen_once': 1, 'reopen_blind': 2, 'reopen_always': 3}
KEPT, REWRITTEN = 0, -1                    # memory: kept until contradicted | rewritten to fit each new world line
NLOOKS = 200


class Cfg(ct.Structure):
    _fields_ = [('speed', ct.c_int), ('move', ct.c_int), ('mem', ct.c_int * 2)] + [(k, ct.c_int) for k in 'after ab cycles skip one first'.split()]


L19 = ct.c_long * 19


class Acc(ct.Structure):
    _fields_ = [('n', ct.c_long), ('right', L19 * 2)] + [(k, L19) for k in 'none onew same stale nofit heard span trusted asked_diff a_was_right'.split()]


@lru_cache(maxsize=1)
def build():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'engine.so'
        subprocess.run(['gcc', '-O3', '-march=native', '-fopenmp', '-shared', '-fPIC', '-o', str(path), str(HERE / 'engine.c'), '-lm'], check=True)
        lib = ct.CDLL(str(path))
    if lib.init() != 0:
        raise RuntimeError('Invalid circuit neighbourhood')
    lib.sheet.restype = ct.c_uint32
    lib.accsize.restype = ct.c_size_t
    if lib.accsize() != ct.sizeof(Acc):
        raise RuntimeError('C and Python Acc sizes differ')
    lib.trace.argtypes = [ct.c_void_p, ct.c_uint64, ct.c_void_p, ct.c_void_p]
    return lib


@lru_cache(maxsize=1)
def world():
    lib = build()
    ans = [[lib.sheet(j) >> q & 1 for q in range(32)] for j in range(480)]
    neighbours = [[lib.neighbour(j, k) for k in range(13)] for j in range(480)]
    fixed = {q for q in range(32) if len({a[q] for a in ans}) == 1}
    return ans, neighbours, fixed


def save(name, columns, rows):
    with (OUT / (name + '.csv')).open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns.split())
        w.writerows(rows)


def looks(seed):
    g, v = random.Random(seed), []
    for _ in range(NLOOKS * 4):
        v += g.sample(range(16), 16)
    return (ct.c_uint8 * len(v))(*v)


LOOKS = [looks(500 + k) for k in range(8)]


def cfg(speed=1, mem=(KEPT, KEPT), after=0, ab=1, cycles=20, skip=2, one=0, first=0, move=0):
    return Cfg(speed, move, (ct.c_int * 2)(*mem), after, ab, cycles, skip, one, first)


def samples(n, k=8, **kw):
    lib, c = build(), cfg(**kw)
    for i in range(k):
        a = Acc()
        lib.sweep(ct.byref(c), ct.c_long(n), ct.c_uint64(100 + i), LOOKS[i], NLOOKS, ct.byref(a))
        yield a


def summary(got):
    cols = list(zip(*got))
    return [round(mean(x), 4) for x in cols], [round(stdev(x) / len(x) ** .5, 4) for x in cols]


def repeat(f, n, k=8, **kw):
    """k repeats with other seeds and other looking orders: means and standard errors of the numbers f returns"""
    return summary(f(a) for a in samples(n, k, **kw))


def average(a, field):
    return sum(field[i] for i in HANDS) / (a.n * len(HANDS))


def right(a):
    return average(a, a.right[0]), average(a, a.right[1])


def ideal(speed, keep=0, single=0, n=1500):
    r = (ct.c_double * 2)()
    build().ideal(speed, 0, ct.c_long(n), 112, 32, ct.c_uint64(5), keep, 1, single, r)
    return round(r[0], 3), round(r[1], 3)


# 1. When does one step change an ending? Counted over all world lines, inputs and next world lines.
def endings():
    ANS, NEXT, FIXED = world()
    kinds = {'another_path': [], 'one_path': []}
    for j in range(480):
        for x in range(16):
            kinds['one_path' if ANS[j][16 + x] else 'another_path'].append(sum(ANS[k][x] != ANS[j][x] for k in NEXT[j]))
    save('endings', 'kind situations moves changed_next_second fewest_safe_next_lines_by_kind', [[k, len(v), 13 * len(v), sum(v), 13 - max(v)] for k, v in kinds.items()])
    alive, n = {k: [0.0] * 17 for k in kinds}, dict.fromkeys(kinds, 0)      # endings that differ between world lines only
    for x in (x for x in range(16) if x not in FIXED):
        p = [1.0] * 480
        for t in range(17):
            for j in range(480):
                k = 'one_path' if ANS[j][16 + x] else 'another_path'
                alive[k][t] += p[j]
                n[k] += t == 0
            p = [sum(p[k] for k in NEXT[j] if ANS[k][x] == ANS[j][x]) / 13 for j in range(480)]
    save('survival', 'second another_path_pct one_path_pct', [[t, *[round(100 * alive[k][t] / n[k], 4) for k in kinds]] for t in range(17)])
    seen = {'nothing': 0, 'only_pokes': 0, 'only_looks': 0, 'both': 0}
    for j in range(480):
        for k in NEXT[j]:
            a, b = ANS[j][:16] != ANS[k][:16], ANS[j][16:] != ANS[k][16:]
            seen['both' if a and b else 'only_looks' if a else 'only_pokes' if b else 'nothing'] += 1
    save('visible_moves', 'answers_changed moves', seen.items())


# 2. How much of the present world can they tell?
def present():
    ANS, _, _ = world()
    commonest = sum(max(s, 480 - s) for s in (sum(a[q] for a in ANS) for q in range(32))) / 480
    rows = []
    for gap in GAPS:
        for name, kw in [(k, dict(after=v)) for k, v in AFTER.items()] + [('reopen_always_trust_8s', dict(after=3, mem=(8, 8))), ('one_person', dict(one=1))]:
            m, s = repeat(right, 4000, speed=gap, **kw)
            rows.append([gap, name, *m, max(s)])
        rows += [[gap, 'knows_how_it_moves', *[ideal(gap)[0]] * 2, ideal(gap)[1]], [gap, 'asks_nothing', commonest, commonest, 0]]
        print('moves every', gap, 's', {r[1]: round(r[2], 2) for r in rows if r[0] == gap}, flush=True)
    m, s = repeat(right, 4000, speed=1, move=1)
    rows.append([1, 'stay_jump_to_any_world_line', *m, max(s)])
    save('present', 'moves_every_s condition a_right_of_32 b_right_of_32 standard_error', rows)
    rows = []
    for gap in GAPS:
        for name, v in AFTER.items():
            m, s = repeat(lambda a: [a.none[18] / a.n], 100000, speed=gap, after=v, cycles=1, skip=0)
            rows.append([gap, name, m[0], s[0]])
    save('one_round', 'moves_every_s after_ab both_wrong_at_end_of_32 standard_error', rows)


# 3. Memory
def memory():
    rows = []
    for gap in (1, 2, 4, 8, 16):
        for length in (1, 2, 3, 4, 5, 6, 8, 12, 16, KEPT):
            for name in ('stay', 'reopen_always'):
                m, _ = repeat(right, 2000, k=4, speed=gap, mem=(length, length), after=AFTER[name])
                rows.append([gap, name, length or 'kept', length or 'kept', *m])
        for pair in ((16, 3), (3, 16), (16, 4), (4, 16)):
            m, _ = repeat(right, 4000, speed=gap, mem=pair)
            rows.append([gap, 'stay', *pair, *m])
    save('memory', 'moves_every_s after_ab a_trusts_s b_trusts_s a_right_of_32 b_right_of_32', rows)
    save('ideal_memory', 'answers_used right_of_32 standard_error', [[k or 'all', *ideal(1, k, n=4000)] for k in (1, 2, 3, 4, 8, 0)])


# 4. The lonely observer: A remembers, B's memory is rewritten whenever the world line moves
def lonely():
    E = build()
    ANS, NEXT, FIXED = world()
    pairs = {'only_a_remembers': (KEPT, REWRITTEN), 'both_remember': (KEPT, KEPT)}
    curve, rows, counts = {}, [], []
    for name, mem in pairs.items():
        rates, curves = [], []
        for i, a in enumerate(samples(100000, speed=1, mem=mem, cycles=1, skip=0)):
            curves.append([100 * a.nofit[j] / a.n for j in HANDS])
            ra, rb = (r[HANDS[-1]] for r in a.right)
            differed = sum(a.asked_diff[j] for j in HANDS)
            correct = sum(a.a_was_right[j] for j in HANDS)
            counts.append([name, 100 + i, 500 + i, a.n, ra, rb, differed, correct])
            rates.append([ra / a.n, rb / a.n, 100 * correct / differed])
        curve[name], _ = summary(curves)
        m, se = summary(rates)
        rows.append([name, *m, *se])
        print(name, 'no fixed circuit fits after 8 s %.1f%%' % curve[name][7], 'right after 16 s', m[:2], flush=True)
    n = 2000000
    buf = (ct.c_long * 64)()
    E.watch(1, 0, ct.c_long(n), 16, ct.c_uint64(11), buf)
    w = [[100 * buf[t * 4 + i] / n for i in range(4)] for t in range(16)]
    stare = []                                                  # one person who keeps asking one and the same place: the best place
    for q in (q for q in range(32) if q not in FIXED):
        p, v = [1.0] * 480, []
        for _ in range(16):
            v.append(100 - 100 * sum(p) / 480)
            p = [sum(p[k] for k in NEXT[j] if ANS[k][q] == ANS[j][q]) / 13 for j in range(480)]
        stare.append(v)
    save('noticing', 'second only_a_remembers_pct both_remember_pct best_single_place_watched_pct separate_a_pct separate_b_pct separate_put_together_pct only_together_pct',
         [[t + 1, curve['only_a_remembers'][t], curve['both_remember'][t], round(max(v[t] for v in stare), 4),
           *[round(100 - w[t][i], 4) for i in (0, 1, 3)], round(w[t][2] - w[t][3], 4)] for t in range(16)])
    save('lonely_counts', 'pair seed looks_seed trials a_right_total_at_16 b_right_total_at_16 differed a_correct_when_differed', counts)
    again, frequencies = {}, []
    for name, mem in pairs.items():
        c, g, buf, n = cfg(mem=mem, cycles=1, skip=0), random.Random(3), (ct.c_int * 256)(), 40000
        repeats, changes = [], []
        for _ in range(n):
            k, last = E.trace(ct.addressof(c), g.getrandbits(63), ct.addressof(LOOKS[1]) + 64 * g.randrange(NLOOKS), ct.addressof(buf)), {}
            asked = changed = 0
            for i in range(k):
                x, q, v = buf[i * 8 + 2:i * 8 + 5]
                if x >= 0:
                    asked, changed, last[q] = asked + (q in last), changed + (q in last and last[q] != v), v
            repeats.append(asked)
            changes.append(changed)
        frequencies.extend([name, a, b, freq] for (a, b), freq in sorted(Counter(zip(repeats, changes)).items()))
        # Ratio of totals. Keep all repeat questions within a trial together.
        rate = sum(changes) / sum(repeats)
        residuals = (b - rate * a for a, b in zip(repeats, changes))
        rate_se = stdev(residuals) / n ** .5 / mean(repeats)
        again[name] = [round(mean(repeats), 4), round(100 * rate, 2),
                       round(stdev(repeats) / n ** .5, 6), round(100 * rate_se, 4)]
    save('repeat_counts', 'pair asked_again changed trials', frequencies)
    save('lonely', 'pair a_right_at_16s b_right_at_16s a_right_when_they_differed_pct '
         'a_right_at_16s_se b_right_at_16s_se a_right_when_they_differed_se_pp '
         'asked_again_of_16 of_these_changed_pct asked_again_of_16_se of_these_changed_se_pp',
         [r + again[r[0]] for r in rows])


def memory_sensitivity():
    """Compare rewriting B's past with trusting unchanged records for a shorter time."""
    counts, rows = [], []
    for b in (REWRITTEN, KEPT, 1, 2, 4, 8):
        rates = []
        for i, a in enumerate(samples(100000, speed=1, mem=(KEPT, b), cycles=1, skip=0)):
            nofit = a.nofit[HANDS[7]]
            ra, rb = (r[HANDS[15]] for r in a.right)
            counts.append([b, 100 + i, 500 + i, a.n, nofit, ra, rb])
            rates.append([100 * nofit / a.n, ra / a.n, rb / a.n])
        m, se = summary(rates)
        rows.append([b, *m, *se])
    save('memory_counts', 'b_memory seed looks_seed trials nofit_at_8 a_right_total_at_16 b_right_total_at_16', counts)
    save('memory_sensitivity', 'b_memory nofit_at_8_pct a_right_at_16 b_right_at_16 nofit_se_pct a_se b_se', rows)


# 5. Logs of whole runs, for check.py
def steps(n=600):
    E = build()
    g, rows = random.Random(77), []
    for run in range(n):
        mem = g.choice([(0, 0), (0, -1), (0, -1), (1, 1), (3, 3), (8, 8), (16, 3), (3, 16)])
        c = dict(speed=g.choice([0, 1, 1, 2, 4]), move=g.choice([0, 0, 0, 1]), after=g.randrange(4), ab=g.choice([0, 1, 1, 2, 3]), cycles=g.choice([1, 2]), one=g.choice([0, 0, 1]), first=g.choice([0, 0, 1]))
        seed, look, buf = g.getrandbits(63), g.randrange(NLOOKS), (ct.c_int * (8 * 40))()
        conf = cfg(mem=mem, skip=0, **c)          # keep a name: trace gets only its address
        for i in range(E.trace(ct.addressof(conf), seed, ct.addressof(LOOKS[0]) + 64 * look, ct.addressof(buf))):
            rows.append([run, seed, look, *c.values(), *mem, *buf[i * 8:i * 8 + 8]])
    save('steps', 'run seed looks speed move after ab cycles one first mem_a mem_b second world_line speaker question answer head_a head_b fits', rows)
    save('looks', 'id a_look b_poke', [[i, ' '.join(map(str, LOOKS[0][64 * i:64 * i + 16])), ' '.join(map(str, LOOKS[0][64 * i + 48:64 * i + 64]))] for i in range(NLOOKS)])


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    endings()
    steps()
    lonely()
    memory_sensitivity()
    present()
    memory()
