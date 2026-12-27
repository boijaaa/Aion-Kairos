"""A-Polisher: A offers options and only says yes or no; B chooses. A no rewinds to the state before the choice.
Python 3.10+ standard library and gcc with OpenMP. Rewrites results/.
    python run.py"""
import csv
import ctypes as ct
import random
import subprocess
import tempfile
from functools import cache
from pathlib import Path
from statistics import mean, stdev

HERE = Path(__file__).resolve().parent
OUT = HERE / 'results'
D, CP = ct.c_double, 12
CHECK = [0, 1, 2, 3, 5, 8, 12, 20, 30, 40, 100, 200]
PICK = {'random': 0, 'polishes': 1, 'probes': 2, 'in_proportion': 3}
KIND = {'fixed': 0, 'no_return_no_habit': 1, 'either_of_two': 3, 'none': 4}


class Cfg(ct.Structure):
    _fields_ = [(k, ct.c_int) for k in 'k pick keep wide leak soft kind T cap'.split()] + [('eps', D), ('flip', D)]


class Out(ct.Structure):
    _fields_ = [('n', D), ('refused', D * CP), ('firsttry', D * 200)] + [(k, D * CP) for k in 'known miss wrong near left'.split()] + \
        [(k, D) for k in 'stuck empty emptyat back redo'.split()] + [('bits', D * 2), ('nbits', D * 2), ('changed', D), ('sizeright', D * CP), ('refhist', D * 64), ('refseen', D),
         ('or_known', D * 4), ('outside', D), ('detected_outside', D), ('attempted', D * 200),
         ('completed_firsttry', D * 200), ('reached', D * CP), ('refused_at_target', D)]


@cache
def build():
    with tempfile.TemporaryDirectory() as directory:
        lib = Path(directory) / 'engine.so'
        subprocess.run(['gcc', '-O3', '-march=native', '-fopenmp', '-shared', '-fPIC', '-o', str(lib), str(HERE / 'engine.c'), '-lm'], check=True)
        lib = ct.CDLL(str(lib))
    if lib.init() != 17716 or lib.outsize() != ct.sizeof(Out):
        raise RuntimeError('Unexpected rule dictionary or result structure')
    lib.trace.argtypes = [ct.c_void_p, ct.c_uint64, ct.c_void_p]
    return lib


def save(name, columns, rows):
    with (OUT / (name + '.csv')).open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns.split())
        w.writerows(rows)


def go(n, seed, k=3, pick='polishes', keep=1, wide=0, promise=0, soft=0, kind='fixed', T=40, cap=200, flip=0):
    c, o = Cfg(k, PICK[pick], keep, wide, promise, soft, KIND[kind], T, cap, .05, flip), Out()
    build().sweep(ct.byref(c), ct.c_long(n), ct.c_uint64(seed), ct.byref(o))
    return o


COURSE = []


def ratio(numerator, denominator, digits=2, scale=100):
    return round(scale * numerator / denominator, digits) if denominator else ''


def standard_error(values):
    return round(stdev(values) / len(values) ** .5, 3) if len(values) > 1 else ''


def pooled(numerators, denominators, digits=2, scale=100):
    # Retain the original rounding for equal-size repeats. Otherwise each
    # observation carries equal weight regardless of the seed it came from.
    if len(set(denominators)) == 1 and denominators[0]:
        return round(mean(scale * x / n for x, n in zip(numerators, denominators)), digits)
    return ratio(sum(numerators), sum(denominators), digits, scale)


def measure(name, n, reps=4, T=40, course=False, windows=None, outside=None, **kw):
    """Pool first choices over attempted slots and endpoint measurements over completed runs."""
    if T not in CHECK or T < 10:
        raise ValueError('Choose a checkpoint with at least ten acceptances')
    got, i = [go(n, 11 + r, T=T, **kw) for r in range(reps)], CHECK.index(T)
    N = int(sum(o.n for o in got))
    reached = [o.reached[i] for o in got]
    completed = int(sum(reached))
    if any(o.reached[i] + o.stuck != o.n for o in got):
        raise ValueError('Incomplete accounting of completed and stopped runs')
    tail = slice(T - 10, T)
    attempts = [sum(o.attempted[tail]) for o in got]
    hits = [sum(o.firsttry[tail]) for o in got]
    completed_hits = [sum(o.completed_firsttry[tail]) for o in got]
    if windows is not None:
        for seed, o in enumerate(got, 11):
            for t in range(T - 10, T):
                windows.append([name, seed, T, t + 1, int(o.n), int(o.firsttry[t]), int(o.attempted[t]),
                                int(o.reached[i]), int(o.completed_firsttry[t])])
    if outside is not None:
        for seed, o in enumerate(got, 11):
            if sum(o.or_known) + o.outside != o.n:
                raise ValueError('Incomplete OR classification')
            outside.append([name, seed, int(o.n), *map(int, o.or_known), int(o.outside),
                            int(o.empty), int(o.detected_outside), round(100 * o.empty / o.n, 4),
                            round(100 * o.detected_outside / o.outside, 4) if o.outside else ''])
    kind, soft = kw.get('kind', 'fixed'), kw.get('soft', 0)
    refusals = [o.refused[i] / o.n for o in got]
    recovered = [100 * o.known[i] / o.reached[i] for o in got if o.reached[i] and kind != 'either_of_two']
    row = [name, kind, kw.get('k', 3), kw.get('pick', 'polishes'), 'kept' if kw.get('keep', 1) else 'wiped',
           'yes' if kw.get('wide') else 'no', T, N, round(mean(refusals), 3), standard_error(refusals),
           pooled([o.known[i] for o in got], reached, 3) if recovered else '', standard_error(recovered),
           pooled([o.miss[i] for o in got], reached), pooled([o.wrong[i] for o in got], reached),
           pooled(hits, attempts), ratio(N - completed, N),
           '' if soft else ratio(sum(o.empty for o in got), N),
           '' if soft else pooled([o.left[i] for o in got], reached, scale=1),
           round(mean(100 * o.refseen / max(o.refused[i], 1) for o in got), 2),
           completed, pooled(completed_hits, [10 * r for r in reached]),
           pooled([o.refused_at_target for o in got], reached, 3, scale=1)]
    if course:
        for t in range(min(T, 40)):
            known = ''
            if t + 1 in CHECK and kind != 'either_of_two':
                j = CHECK.index(t + 1)
                known = ratio(sum(o.known[j] for o in got), sum(o.reached[j] for o in got), 3)
            first = ratio(sum(o.firsttry[t] for o in got), sum(o.attempted[t] for o in got), 3)
            COURSE.append([name, t + 1, first, known, round(sum(sum(o.refhist[:t + 1]) for o in got) / N, 4)])
    print(name, 'refused %.2f' % row[8], 'knows %.1f%%' % row[10] if recovered else 'recovery n/a', flush=True)
    return row


def save_windows_and_outside(windows, outside):
    save('first_try_windows', 'setting seed target acceptance runs first_try_accepted attempted completed_runs completed_first_try_accepted', windows)
    save('outside', 'setting seed runs equivalent_size_0 equivalent_size_1 equivalent_size_2 equivalent_size_3 '
         'outside_runs contradicted outside_contradicted contradicted_pct outside_contradicted_pct', outside)


def outcomes():
    windows, outside = [], []
    rows = [measure('polishes', 2000, course=True, windows=windows), measure('probes', 2000, course=True, pick='probes', windows=windows), measure('random', 1000, pick='random'),
            measure('random_wiped', 1000, pick='random', keep=0), measure('polishes_wiped', 500, keep=0, cap=100, windows=windows)]
    for k in (2, 4, 6, 10):
        rows += [measure(f'polishes_{k}', 1000, k=k), measure(f'probes_{k}', 1000, k=k, pick='probes')]
    rows += [measure('polishes_200_steps', 250, T=200, cap=400, windows=windows), measure('probes_200_steps', 250, T=200, pick='probes', cap=400, windows=windows)]
    a = dict(kind='no_return_no_habit')
    rows += [measure('habit_random', 1000, course=True, pick='random', **a), measure('habit_polishes', 1000, course=True, **a), measure('habit_probes', 1000, pick='probes', **a),
             measure('habit_polishes_soft', 150, soft=1, **a), measure('habit_polishes_wide', 1000, wide=1, **a), measure('habit_probes_wide', 1000, course=True, pick='probes', wide=1, **a)]
    for p in ('polishes', 'probes'):
        rows += [measure(p + '_outside', 500, pick=p, kind='either_of_two', outside=outside), measure(p + '_no_rule', 250, pick=p, kind='none'),
                 measure(p + '_flips_strict', 250, pick=p, flip=.05), measure(p + '_flips_soft', 250, pick=p, flip=.05, soft=1)]
    save_windows_and_outside(windows, outside)
    save('outcomes', 'setting rule_of_a options b_chooses refusals_in_record b_thinks_of_way_rules acceptances runs refusals refusals_se recovered_pct recovered_se '
         'would_accept_but_b_says_no_pct would_refuse_but_b_says_yes_pct first_try_accepted_last10_pct stuck_pct contradicted_pct rules_possible refusals_on_accepted_state_pct '
         'completed_runs first_try_accepted_last10_completed_pct refusals_completed', rows)
    save('course', 'setting acceptance first_try_accepted_pct recovered_pct refusals_so_far', COURSE)
    z = (D * 3)()
    build().ceiling(ct.c_long(40000), ct.c_uint64(1), z)
    save('limit', 'recoverable_at_all_pct rules_alike_mean states_open_to_question_mean', [[round(100 * z[0], 2), round(z[1], 3), round(z[2], 1)]])


def runs(n=120):
    g, rows = random.Random(6), []
    for i in range(n):
        s = dict(k=g.choice([2, 3, 4, 6, 10]), pick=g.choice([0, 1, 1, 2, 2]), keep=g.choice([0, 1, 1]), wide=g.choice([0, 0, 1]), kind=g.choice([0, 0, 1]), steps=g.choice([8, 20, 40]), cap=30)
        seed, buf = g.getrandbits(62), (ct.c_int * 32000)()
        c = Cfg(s['k'], s['pick'], s['keep'], s['wide'], 0, 0, s['kind'], s['steps'], s['cap'], .05, 0)
        for j in range(build().trace(ct.addressof(c), seed, ct.addressof(buf))):
            rows.append([i, *s.values(), seed, *buf[j * 8:j * 8 + 8]])
    save('runs', 'run k pick keep wide kind steps cap seed step state chosen accepted options_left true_rule true_way_rule rules_possible', rows)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    runs()
    outcomes()
