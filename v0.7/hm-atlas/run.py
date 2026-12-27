"""HM/ATLAS: twelve people in a table of four groups (rows) and three places (columns), read across, then down.
Python 3.10+ standard library and gcc with OpenMP. Rewrites results/.
    python run.py"""
import csv
import ctypes as ct
import itertools
import random
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path
from statistics import mean, stdev

HERE = Path(__file__).resolve().parent
OUT = HERE / 'results'
D, CK = ct.c_double, 7
# solos per person (A..L) in the three sections: as in the song, and the same number for everyone
SONG = [[4, 2, 2, 4, 2, 3, 4, 2, 2, 3, 2, 3], [4, 2, 2, 4, 2, 2, 3, 2, 2, 2, 2, 2], [2] * 12]
EVEN = [[3] * 12, [2] * 12, [2] * 12]
# R rows (the group), C columns (same place), D one from each of four groups with mixed places, T three groups with all three places
PLANS = ['CRR', 'RCR', 'RRC', 'RRR', 'RRD', 'RRT', 'CCC']
FACTS = dict(ni=5, facts=1)


class Cfg(ct.Structure):
    _fields_ = [('world', ct.c_int), ('plan', ct.c_char * 4), ('call', ct.c_int * 3), ('all', ct.c_int), ('nall', ct.c_int), ('when', ct.c_int), ('hear', ct.c_int),
                ('count', (ct.c_int * 12) * 3), ('colorder', ct.c_int * 3), ('start', ct.c_int), ('right', D), ('odd', D)]


class Out(ct.Structure):
    _fields_ = [('n', D)] + [(k, D * CK) for k in 'err allwrong blind perfect heads'.split()] + [(k, D * 3) for k in 'hits diffs solos idle'.split()] + \
        [('found', D), ('spread', D), ('blind0', D), ('rolewrong', (D * 3) * CK)]


@lru_cache(maxsize=1)
def build():
    with tempfile.TemporaryDirectory() as tmp:
        lib = Path(tmp) / 'engine.so'
        subprocess.run(['gcc', '-O3', '-march=native', '-fopenmp', '-shared', '-fPIC',
                        '-Wall', '-Wextra', '-o', str(lib), str(HERE / 'engine.c')], check=True)
        lib = ct.CDLL(str(lib))
    if (lib.cfgsize(), lib.outsize()) != (ct.sizeof(Cfg), ct.sizeof(Out)):
        raise RuntimeError('Python/C structure size mismatch')
    lib.trace.argtypes = [ct.c_void_p, ct.c_uint64, ct.c_void_p]
    return lib


NOW = [None]
BUDGET = 'solo_slots_per_run idle_per_run solo_questions_per_run'


def cfg(plan, ni=4, facts=0, all_call=0, when=7, hear=0, count=SONG, call=None, mode=1, order=(1, 2, 0), start=1, right=.7, odd=.1):
    if NOW[0] != ni:
        if ni not in (4, 5, 6):
            raise ValueError('ni must be 4, 5 or 6')
        build().init(ni)
        NOW[0] = ni
    call = call or [mode * (p == 'R') for p in plan]             # only the rows begin with a joint call, as in the song
    return Cfg(facts, plan.encode(), (ct.c_int * 3)(*call), all_call, 7, when, hear, ((ct.c_int * 12) * 3)(*[(ct.c_int * 12)(*x) for x in count]), (ct.c_int * 3)(*order), start, right, odd)


def measure(plan, n=15000, reps=8, **kw):
    c, got = cfg(plan, **kw), []
    for r in range(reps):
        o = Out()
        build().sweep(ct.byref(c), ct.c_long(n), ct.c_uint64(21 + r), ct.byref(o))
        got.append(o)
    third = [o.err[5] / o.n for o in got]
    f = [lambda o: o.err[1] / o.n, lambda o: o.err[2] / o.n, lambda o: o.err[3] / o.n]
    g = [lambda o: o.err[6] / o.n, lambda o: 100 * o.perfect[5] / o.n, lambda o: 100 * o.perfect[6] / o.n,
         lambda o: o.blind0 / o.n / 4, lambda o: 100 * o.found / o.blind0 if o.blind0 else 0, lambda o: 100 * o.spread / o.blind0 if o.blind0 else 0]
    # A scheduled solo may be idle. The separate all-group checks are not solos.
    slots = sum(sum(o.solos) for o in got)
    idle = sum(sum(o.idle) for o in got)
    runs = n * reps
    if slots != runs * sum(map(sum, c.count)) or not 0 <= idle <= slots:
        raise RuntimeError('Invalid solo counts')
    return [runs, *[round(mean(h(o) for o in got), 3) for h in f],
            round(mean(third), 4), round(stdev(third) / reps ** .5, 4),
            *[round(mean(h(o) for o in got), 3) for h in g],
            int(slots / runs), idle / runs, (slots - idle) / runs]


def save(name, columns, rows):
    with (OUT / (name + '.csv')).open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns.split())
        w.writerows(rows)


SETS = {
    'facts96_all_hear': dict(hear=1, **FACTS), 'facts96_unit_hears': FACTS, 'circuits48_unit_hears': {},
    'facts96_all_hear_with_all_calls': dict(hear=1, all_call=1, **FACTS), 'facts96_unit_hears_with_all_calls': dict(all_call=1, **FACTS), 'circuits48_unit_hears_with_all_calls': dict(all_call=1),
    'circuits48_unit_hears_all_call_only_at_end': dict(all_call=1, when=4), 'circuits48_unit_hears_all_calls_by_majority': dict(all_call=2),
    'facts96_all_hear_no_group_call': dict(hear=1, mode=0, **FACTS), 'facts96_unit_hears_no_group_call': dict(mode=0, **FACTS), 'circuits48_unit_hears_no_group_call': dict(mode=0),
    'facts96_unit_hears_call_shares_nothing': dict(mode=2, **FACTS), 'circuits48_unit_hears_call_shares_nothing': dict(mode=2),
    'facts96_all_hear_equal_solos': dict(hear=1, count=EVEN, **FACTS), 'facts96_unit_hears_equal_solos': dict(count=EVEN, **FACTS), 'circuits48_unit_hears_equal_solos': dict(count=EVEN),
    'circuits48_unit_hears_groups_not_alike': dict(start=-1),
    'facts192_all_hear': dict(ni=6, facts=1, hear=1), 'facts192_unit_hears': dict(ni=6, facts=1),
    'facts96_all_hear_groups_right_60': dict(hear=1, right=.6, **FACTS), 'facts96_all_hear_groups_right_80': dict(hear=1, right=.8, **FACTS),
    'circuits96_unit_hears': dict(ni=5, n=3000), 'circuits192_unit_hears': dict(ni=6, n=500),
    'circuits48_all_hear': dict(hear=1), 'circuits96_all_hear': dict(ni=5, n=3000, hear=1), 'circuits192_all_hear': dict(ni=6, n=500, hear=1)}


def runs(n=150):
    g, rows = random.Random(8), []
    for i in range(n):
        facts = g.choice([0, 0, 1])
        ni, plan = g.choice([4, 5]) if facts else 4, ''.join(g.choice('RRCCDT') for _ in range(3))
        call, all_call, when, hear, solos = [g.choice([0, 1, 1, 2]) for _ in range(3)], g.choice([0, 1, 2]), g.choice([4, 7]), g.choice([0, 0, 1]), g.choice(['song', 'even'])
        order, start, seed = g.choice([(1, 2, 0), (0, 1, 2), (2, 0, 1)]), g.choice([-1, 0, 1, 1]), g.getrandbits(62)
        c, buf = cfg(plan, ni, facts, all_call, when, hear, SONG if solos == 'song' else EVEN, call if any(call) else [0, 0, 1], order=order, start=start), (ct.c_int * (17 * 400))()
        for j in range(build().trace(ct.addressof(c), seed, ct.addressof(buf))):
            rows.append([i, ni, facts, plan, ''.join(map(str, c.call)), all_call, when, hear, solos, ''.join(map(str, order)), start, seed, ' '.join(map(str, buf[j * 17:j * 17 + 17]))])
    save('runs', 'run inputs facts plan calls all_call when all_hear solos column_order start seed step', rows)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    runs()
    rows = []
    for name, kw in SETS.items():
        rows += [[name, p, *measure(p, **kw)] for p in PLANS]
        print(name, {r[1]: r[6] for r in rows[-len(PLANS):]}, flush=True)
    save('outcomes', 'setting sections runs wrong_after_1 wrong_after_1_and_all_call wrong_after_2 wrong_after_3 wrong_after_3_se wrong_at_end all_twelve_right_after_3_pct all_twelve_right_at_end_pct '
         'group_blind_spots_before_3 found_pct spread_to_all_three_pct ' + BUDGET, rows)
    rows = []
    for name in ('facts96_all_hear', 'circuits48_unit_hears'):
        for o in itertools.permutations(range(3)):
            result = measure('RRC', order=o, **SETS[name])
            columns = ' '.join(('ADGJ', 'BEHK', 'CFIL')[c] for c in o)
            rows.append([name, columns, *result[4:6], *result[-3:]])
    save('column_orders', 'setting columns wrong_after_3 standard_error ' + BUDGET, rows)
