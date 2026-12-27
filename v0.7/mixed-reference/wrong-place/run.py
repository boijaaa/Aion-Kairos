"""Rejecting proposals and then searching, in the 480 circuits of v0.6.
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
D, V, TOTAL = ct.c_double, 20, 8                         # eight looks in all: five proposals and three more
KINDS = ('alike', 'scattered', 'any')
WAYS = [('1 nearest of the five', k) for k in KINDS] + [('2 search from the start', '')] + \
    [(w, k) for w in ('3 reject, then search', '4 reject without reasons', '5 reject, forget, then search') for k in KINDS]
VERSIONS = {'main': (0, 0, 20_000_000), 'near by wiring': (1, 0, 4_000_000), 'a place not said yet': (0, 1, 4_000_000)}


class Cfg(ct.Structure):
    _fields_ = [('near', ct.c_int), ('fresh', ct.c_int)]


class Stat(ct.Structure):
    _fields_ = [('n', D), ('by', D * (V + 1)), ('views', D), ('views2', D), ('missed', D * (V + 1)), ('gap', D * (V + 1)), ('hist', D * 33), ('left_n', D), ('left', D)]


Table = Stat * (len(WAYS) * 2)


@cache
def build():
    lib = Path(tempfile.mkdtemp()) / 'engine.so'
    subprocess.run(['gcc', '-O3', '-march=native', '-fopenmp', '-shared', '-fPIC', '-o', str(lib), str(HERE / 'engine.c')], check=True)
    lib = ct.CDLL(str(lib))
    lib.init()
    assert lib.statsize() == ct.sizeof(Stat)
    return lib


def sweep(near, fresh, n, seed=1):
    t = Table()
    build().sweep(ct.byref(Cfg(near, fresh)), ct.c_long(n), ct.c_uint64(seed), t)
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
    outcomes, curve, gaps = [], [], []
    for version, t in done.items():
        for i, (way, kind) in enumerate(WAYS):
            inside, outside = values(t[2 * i]), values(t[2 * i + 1])
            for where, s in (('all', add(inside, outside)), ('inside', inside), ('outside', outside)):
                n, by = s['n'], s['by']
                mean = s['views'] / n
                in_time = sum(v * (by[v] - by[v - 1]) for v in range(1, TOTAL + 1)) / by[TOTAL] if by[TOTAL] and way[0] != '1' else ''
                outcomes.append([version, way, kind, where, int(n), round(100 * by[TOTAL] / n, 4), round(100 * (by[TOTAL] / n * (1 - by[TOTAL] / n) / n) ** .5, 4),
                                 *(['', ''] if way[0] == '1' else [round(mean, 4), round(((s['views2'] / n - mean ** 2) / n) ** .5, 4)]), round(in_time, 4) if in_time != '' else '',
                                 round(s['gap'][TOTAL] / s['missed'][TOTAL], 4) if s['missed'][TOTAL] else '', round(s['left'] / s['left_n'], 4) if s['left_n'] else ''])
                if way[0] != '1':
                    curve += [[version, way, kind, where, v, round(100 * by[v] / n, 4), round(s['gap'][v] / s['missed'][v], 4) if s['missed'][v] else ''] for v in range(1, V + 1)]
                if version == 'main':
                    gaps.append([way, kind, where, *[round(100 * x / n, 4) for x in s['hist'][:33]]])
    save('outcomes', 'version way proposals target trials reached_pct standard_error looks_until_reached looks_standard_error looks_of_those_who_reached_in_time gap_of_those_who_did_not candidates_left_after_five', outcomes)
    save('curve', 'version way proposals target looks reached_pct gap_of_those_who_did_not', curve)
    save('gaps', 'way proposals target ' + ' '.join(f'gap_{i}_pct' for i in range(33)), gaps)


def runs(per=200):
    """full logs of single runs, for check.py"""
    rng, rows = random.Random(5), []
    for near, fresh in ((0, 0), (1, 0), (0, 1)):
        for _ in range(per):
            seed, t, log = rng.getrandbits(60), Table(), (ct.c_int * (1000 * len(WAYS)))()
            build().one(ct.byref(Cfg(near, fresh)), ct.c_uint64(seed), t, log)
            for i, (way, kind) in enumerate(WAYS):
                side = 0 if t[2 * i].n else 1
                s = values(t[2 * i + side])
                got = log[1000 * i:1000 * i + 1000]
                seen = got[:5] if way[0] == '1' else got[1:1 + 2 * got[0]:2]
                said = [] if way[0] == '1' else got[2:2 + 2 * got[0]:2]
                reached = next((v for v in range(1, V + 1) if s['by'][v]), 0)
                rows.append([seed, near, fresh, way, kind, ('inside', 'outside')[side], ' '.join(map(str, seen)), ' '.join(map(str, said)), reached, round(s['views'], 6), int(s['gap'][TOTAL]), int(s['left'])])
    save('runs', 'seed near fresh way proposals target seen said reached looks gap_at_eight left_after_five', rows)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    runs()
    done = {}
    for version, (near, fresh, n) in VERSIONS.items():
        t0 = time.time()
        done[version] = sweep(near, fresh, n)
        print(version, n, 'trials', round(time.time() - t0), 's', flush=True)
    tables(done)
