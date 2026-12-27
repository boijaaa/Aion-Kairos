"""Against the Rule: one observer whose own guesses return as evidence for the next intervention.
Python 3.10+ standard library and gcc with OpenMP. Rewrites results/.
    python run.py"""
import csv
import ctypes as ct
import itertools
import subprocess
import tempfile
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / 'results'
GAINS = [.85, .9, 1, 1.1, 1.18, 1.3, 1.6]
D = ct.c_double


@cache
def build():
    with tempfile.TemporaryDirectory() as directory:
        lib = Path(directory) / 'engine.so'
        subprocess.run(['gcc', '-O3', '-march=native', '-ffp-contract=off', '-fopenmp', '-shared', '-fPIC', '-o', str(lib), str(HERE / 'engine.c'), '-lm'], check=True)
        lib = ct.CDLL(str(lib))
    lib.init()
    return lib


def go(ops='IOMI', gain=1.18, read=.5, passes=.7, thinks=.9, trust=.9, fill=1, rule=0, rounds=20, stop=.95, n=10000, seed=1, log=None):
    """ops: I intervene, O observe, M amplify. fill=1: an unread reply becomes the expected one; 0: admitted as unread."""
    o, p = (D * 6)(), (D * (4 * rounds))()
    build().sweep(ops.encode(), D(gain), D(read), D(passes), D(thinks), D(trust), fill, rule, rounds, D(stop), ct.c_long(n), ct.c_uint64(seed), o, p, log)
    ended, true, false = (100 * x for x in o[:3])
    return [round(true, 2), round(false, 2), round(100 - ended, 2), round(o[4] / o[0], 2) if o[0] else ''], [p[i * 4:i * 4 + 4] for i in range(rounds)]


def save(name, columns, rows):
    with (OUT / (name + '.csv')).open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns.split())
        w.writerows(rows)


WAY = {1: 'fills_in', 0: 'admits'}
END = 'truly_reached_pct falsely_sure_pct not_ended_pct mean_rounds'

if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    save('endings', 'rule reply_readable unread_reply gain ' + END,
         [[rule, r, WAY[f], g, *go(gain=g, read=r, fill=f, rule=rule)[0]] for rule in (0, 1) for r, f in ((.5, 1), (.5, 0), (1, 1)) for g in GAINS])
    settings = [('base', {}), ('no_amplification', dict(gain=1)), ('right_about_success', dict(thinks=.7)), ('right_about_success_no_amplification', dict(thinks=.7, gain=1)),
                ('right_about_success_gain_0.85', dict(thinks=.7, gain=.85)), ('stops_at_99pct', dict(stop=.99)), ('trusts_readings_at_0.8', dict(trust=.8)),
                ('observes_twice', dict(ops='IOOMI')), ('observes_last', dict(ops='IOMIO'))]
    save('settings', 'setting rule unread_reply ' + END, [[k, rule, WAY[f], *go(rule=rule, fill=f, **kw)[0]] for k, kw in settings for rule in (0, 1) for f in (1, 0)])
    save('arrangements', 'order_in_round rule ' + END, [[o, rule, *go(o, rule=rule)[0]] for o in sorted(set(map(''.join, itertools.permutations('IOMI')))) for rule in (0, 1)])
    rows = []
    for name, r, n in (('nothing_readable', 0, 1000), ('half_readable', .5, 5000)):
        for f in (1, 0):
            for g in (.7, .85, 1, 1.18):
                p = go('OM', g, r, fill=f, stop=2, n=n)[1]
                rows += [[name, WAY[f], g, t + 1, round(p[t][0], 3), round(p[t][1], 3)] for t in range(20)]
    save('watching', 'replies unread_reply gain round thinks_right_of_32 truly_right_of_32', rows)
    rows = []
    for rule in (0, 1):
        for r, f in ((.5, 1), (.5, 0), (1, 1)):
            for g in (.85, 1.18):
                log = (ct.c_int * 100)()
                go(gain=g, read=r, fill=f, rule=rule, n=100, seed=7, log=log)
                rows += [[rule, r, f, g, 7, i, x // 2, x % 2] for i, x in enumerate(log)]
    save('runs', 'rule reply_readable fill gain seed run ended_in_round truly_reached', rows)
