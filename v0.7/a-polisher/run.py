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
         ('or_known', D * 4), ('outside', D), ('detected_outside', D)]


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


def measure(name, n, reps=4, T=40, course=False, windows=None, outside=None, **kw):
    """refusals until T acceptances and what B then knows; means and standard errors over repeats with other seeds"""
    if T not in CHECK or T < 10:
        raise ValueError('Choose a checkpoint with at least ten acceptances')
    got, i = [go(n, 11 + r, T=T, **kw) for r in range(reps)], CHECK.index(T)
    if windows is not None:
        for seed, o in enumerate(got, 11):
            for t in range(T - 10, T):
                windows.append([name, seed, T, t + 1, int(o.n), int(o.firsttry[t])])
    if outside is not None:
        for seed, o in enumerate(got, 11):
            if sum(o.or_known) + o.outside != o.n:
                raise ValueError('Incomplete OR classification')
            outside.append([name, seed, int(o.n), *map(int, o.or_known), int(o.outside),
                            int(o.empty), int(o.detected_outside), round(100 * o.empty / o.n, 4),
                            round(100 * o.detected_outside / o.outside, 4) if o.outside else ''])
    f = [lambda o: o.refused[i] / o.n, lambda o: 100 * o.known[i] / o.n]
    g = [lambda o: 100 * o.miss[i] / o.n, lambda o: 100 * o.wrong[i] / o.n, lambda o: 10 * sum(o.firsttry[T - 10:T]) / o.n, lambda o: 100 * o.stuck / o.n,
         lambda o: 100 * o.empty / o.n, lambda o: o.left[i] / o.n, lambda o: 100 * o.refseen / max(o.refused[i], 1)]
    row = [name, kw.get('kind', 'fixed'), kw.get('k', 3), kw.get('pick', 'polishes'), 'kept' if kw.get('keep', 1) else 'wiped', 'yes' if kw.get('wide') else 'no', T, n * reps]
    for h in f:
        v = [h(o) for o in got]
        row += [round(mean(v), 3), round(stdev(v) / reps ** .5, 3)]
    row += [round(mean(h(o) for o in got), 2) for h in g]
    if course:
        N = sum(o.n for o in got)
        for t in range(40):
            known = round(100 * sum(o.known[CHECK.index(t + 1)] for o in got) / N, 3) if t + 1 in CHECK else ''
            COURSE.append([name, t + 1, round(100 * sum(o.firsttry[t] for o in got) / N, 3), known, round(sum(sum(o.refhist[:t + 1]) for o in got) / N, 4)])
    print(name, 'refused %.2f knows %.1f%%' % (row[8], row[10]), flush=True)
    return row


def save_windows_and_outside(windows, outside):
    save('first_try_windows', 'setting seed target acceptance runs first_try_accepted', windows)
    save('outside', 'setting seed runs equivalent_size_0 equivalent_size_1 equivalent_size_2 equivalent_size_3 '
         'outside_runs contradicted outside_contradicted contradicted_pct outside_contradicted_pct', outside)


def outcomes():
    windows, outside = [], []
    rows = [measure('polishes', 2000, course=True, windows=windows), measure('probes', 2000, course=True, pick='probes', windows=windows), measure('random', 1000, pick='random'),
            measure('random_wiped', 1000, pick='random', keep=0), measure('polishes_wiped', 500, keep=0, cap=100)]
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
         'would_accept_but_b_says_no_pct would_refuse_but_b_says_yes_pct first_try_accepted_last10_pct stuck_pct contradicted_pct rules_possible refusals_on_accepted_state_pct', rows)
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
