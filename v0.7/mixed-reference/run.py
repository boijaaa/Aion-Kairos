"""Keep one place that fits and change all the rest: a search among the 480 circuits of v0.6.
Python 3.10+ standard library and gcc with OpenMP. Rewrites results/.
    python run.py"""
import csv
import ctypes as ct
import random
import subprocess
import tempfile
import time
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / 'results'
D, V, TOTAL = ct.c_double, 20, 8                         # eight looks in all: five proposals and three more, or eight on the net
STARTS = ('none', 'alike', 'scattered')
TOLD = ('wrong', 'fits')
NEXT = ('like the rejected', 'any', 'unlike the rejected', 'likeliest', 'rarest told, like', 'rarest told, any', 'rarest told, unlike')
WAYS = [(s, t, n) for s in STARTS for t in TOLD for n in NEXT]
VERSIONS = {'main': (0, 0, 0, 2_000_000), 'near by wiring': (1, 0, 0, 500_000), 'a place not told yet': (0, 1, 0, 500_000), 'next look by wiring': (0, 0, 1, 2_000_000)}


class Cfg(ct.Structure):
    _fields_ = [('near', ct.c_int), ('fresh', ct.c_int), ('make', ct.c_int)]


class Stat(ct.Structure):
    _fields_ = [('n', D), ('by', D * (V + 1)), ('views', D), ('views2', D), ('missed', D * (V + 1)), ('gap', D * (V + 1)), ('left_n', D), ('left', D), ('side_n', D), ('side', D)]


Table = Stat * (len(WAYS) * 2)


@cache
def build():
    lib = Path(tempfile.mkdtemp()) / 'engine.so'
    subprocess.run(['gcc', '-O3', '-march=native', '-fopenmp', '-shared', '-fPIC', '-o', str(lib), str(HERE / 'engine.c'), '-lm'], check=True)
    lib = ct.CDLL(str(lib))
    lib.init()
    assert (lib.statsize(), lib.ways()) == (ct.sizeof(Stat), len(WAYS))
    return lib


def sweep(near, fresh, make, n, seed=1):
    t = Table()
    build().sweep(ct.byref(Cfg(near, fresh, make)), ct.c_long(n), ct.c_uint64(seed), t)
    return t


def values(s):
    return {f: list(getattr(s, f)) if t is not D else getattr(s, f) for f, t in Stat._fields_}


def add(a, b):
    return {k: [x + y for x, y in zip(a[k], b[k])] if isinstance(a[k], list) else a[k] + b[k] for k in a}


def save(name, columns, rows):
    with (OUT / (name + '.csv')).open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns.split())
        w.writerows(rows)


def tables(done):
    outcomes, curve = [], []
    for version, t in done.items():
        for i, way in enumerate(WAYS):
            inside, outside = values(t[2 * i]), values(t[2 * i + 1])
            for where, s in (('all', add(inside, outside)), ('inside', inside), ('outside', outside)):
                n, by = s['n'], s['by']
                mean, p = s['views'] / n, by[TOTAL] / n
                outcomes.append([version, *way, where, int(n), round(100 * p, 4), round(100 * (p * (1 - p) / n) ** .5, 4), round(mean, 4), round(((s['views2'] / n - mean ** 2) / n) ** .5, 4),
                                 round(s['gap'][TOTAL] / s['missed'][TOTAL], 4), round(s['left'] / s['left_n'], 4), round(s['side'] / s['side_n'], 4) if s['side_n'] else ''])
                curve += [[version, *way, where, v, round(100 * by[v] / n, 4), round(s['gap'][v] / s['missed'][v], 4) if s['missed'][v] else ''] for v in range(1, V + 1)]
    save('outcomes', 'version proposals told next target trials reached_pct standard_error looks_until_reached looks_standard_error gap_of_those_who_did_not candidates_left_after_five side_of_the_likeliest', outcomes)
    save('curve', 'version proposals told next target looks reached_pct gap_of_those_who_did_not', curve)


def runs(per=70):
    """full logs of single runs, for check.py"""
    rng, rows = random.Random(6), []
    for near, fresh, make in ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)):
        for _ in range(per):
            seed, t, log = rng.getrandbits(60), Table(), (ct.c_int * (1000 * len(WAYS)))()
            build().one(ct.byref(Cfg(near, fresh, make)), ct.c_uint64(seed), t, log)
            for i, way in enumerate(WAYS):
                side = 0 if t[2 * i].n else 1
                s, got = values(t[2 * i + side]), log[1000 * i:1000 * i + 1000]
                rows.append([seed, near, fresh, make, *way, ('inside', 'outside')[side], ' '.join(map(str, got[1:1 + 2 * got[0]:2])), ' '.join(map(str, got[2:2 + 2 * got[0]:2])),
                             int(s['views']), int(s['gap'][TOTAL]), int(s['left']), round(s['side'], 6) if s['side_n'] else ''])
    save('runs', 'seed near fresh make proposals told next target seen places looks gap_at_eight left_after_five side', rows)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    runs()
    done = {}
    for version, (near, fresh, make, n) in VERSIONS.items():
        t0 = time.time()
        done[version] = sweep(near, fresh, make, n)
        print(version, n, 'trials', round(time.time() - t0), 's', flush=True)
    tables(done)
