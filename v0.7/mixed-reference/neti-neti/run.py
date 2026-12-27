"""Neti Neti: does rejecting proposals help when a reason can be given only for the proposals?
Python 3.10+ standard library and gcc with OpenMP. Rewrites results/.
    python run.py"""
import csv
import ctypes as ct
import subprocess
import tempfile
import time
from functools import cache
from pathlib import Path
from statistics import mean, stdev

HERE = Path(__file__).resolve().parent
OUT = HERE / 'results'
BATCHES, LAST = 10, 40                                   # one batch is every centre of the 240 with every target: 230,400 trials
KINDS = ('alike', 'any', 'scattered')
# (reasons for the proposals, reasons for what the search finds, proposals)
WAYS = [('no proposals', 'yes', ''), ('no proposals', 'no', '')] + [(p, s, k) for p, s in (('yes', 'yes'), ('no', 'no'), ('forgotten', 'yes'), ('yes', 'no')) for k in KINDS]


class Stat(ct.Structure):
    _fields_ = [('n', ct.c_long), ('sum', ct.c_long), ('by', ct.c_long * (LAST + 1))]


@cache
def build():
    lib = Path(tempfile.mkdtemp()) / 'engine.so'
    subprocess.run(['gcc', '-O3', '-march=native', '-fopenmp', '-shared', '-fPIC', '-o', str(lib), str(HERE / 'engine.c')], check=True)
    lib = ct.CDLL(str(lib))
    lib.init()
    assert lib.statsize() == ct.sizeof(Stat)
    lib.batch.argtypes = [ct.c_uint64, ct.c_void_p]
    lib.batch.restype = None
    return lib


def batch(seed):
    t = ((Stat * 2) * len(WAYS))()
    build().batch(seed, t)
    out = []
    for way in t:
        inside, outside = [[s.n, s.sum, *s.by] for s in way]
        out.append({'all': [x + y for x, y in zip(inside, outside)], 'inside': inside, 'outside': outside})
    return out


def save(name, columns, rows):
    with (OUT / (name + '.csv')).open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns.split())
        w.writerows(rows)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    t0 = time.time()
    done = []
    for seed in range(1, BATCHES + 1):
        done.append(batch(seed))
        print('batch', seed, 'of', BATCHES, round(time.time() - t0), 's', flush=True)
    outcomes, curve = [], []
    for i, way in enumerate(WAYS):
        for where in ('all', 'inside', 'outside'):
            part = [d[i][where] for d in done]
            n = sum(p[0] for p in part)
            row = [*way, where, n]
            for measure in (lambda p: p[1] / p[0], lambda p: 100 * sum(p[2:2 + 8 + 1]) / p[0], lambda p: 100 * sum(p[2:2 + 10 + 1]) / p[0]):
                v = [measure(p) for p in part]
                row += [round(mean(v), 4), round(stdev(v) / BATCHES ** .5, 4)]
            outcomes.append(row)
            if where == 'all':
                curve += [[*way, k, round(100 * sum(sum(p[2:2 + k + 1]) for p in part) / n, 4)] for k in range(1, LAST + 1)]
    save('outcomes', 'reasons_for_proposals reasons_for_found proposals target trials looks_until_reached looks_standard_error reached_in_8_pct reached_in_8_standard_error reached_in_10_pct reached_in_10_standard_error', outcomes)
    save('curve', 'reasons_for_proposals reasons_for_found proposals looks reached_pct', curve)
