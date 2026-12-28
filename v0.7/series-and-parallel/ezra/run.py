"""EzRa: does agreeing first help when two people have different names for the same things?
Python 3.10+ standard library and gcc with OpenMP. Rewrites results/ (about 20 minutes on two cores).
    python run.py"""
import csv
import ctypes as ct
import random
import subprocess
import tempfile
import time
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path
from statistics import mean, stdev

HERE = Path(__file__).resolve().parent
OUT = HERE / 'results'
U, EV, PAIRS, SEED = ct.c_uint64, 40, 400, 2026
# what the two bring into line in the middle (0 nothing, 1 the names, 2 names and answers = a joint answer),
# and when the next to speak takes another circuit (0 never, 1 if they agree by themselves, 2 always)
WAYS = {'nothing / never': (0, 0), 'nothing / if agreed': (0, 1), 'nothing / always': (0, 2),
        'names / never': (1, 0), 'names / if agreed': (1, 1), 'names / always': (1, 2),
        'joint answer / never': (2, 0), 'joint answer / reopen': (2, 2)}
OPTIONS = dict(known=0, different=1, price=1, start=0, ties=0, hands=(6, 6, 4), together=0, choose=0)
MAIN, TWICE, KNOWN = 'different names', 'together twice', 'same names known'
SETTINGS = {MAIN: (2_000_000, {}),
            KNOWN: (600_000, dict(different=0, known=1)),
            'same names not known': (400_000, dict(different=0)),
            TWICE: (600_000, dict(together=3)),                          # the questions in the middle are seen by both at once, each in names of their own
            'together first only': (400_000, dict(together=1)),
            'together second only': (400_000, dict(together=2)),
            'together twice at chosen places': (400_000, dict(together=3, choose=1)),
            '30 questions': (800_000, dict(hands=(10, 10, 8))),
            'all 32 questions': (400_000, dict(hands=(10, 10, 10))),
            'renaming is free': (60_000, dict(price=0)),
            'renaming costs 3': (300_000, dict(price=3)),
            'first dictionaries at random': (300_000, dict(start=1)),
            'ties to larger numbers': (300_000, dict(ties=1))}
DIFFERENCES = [('joint answer / reopen', 'nothing / if agreed'), ('names / always', 'joint answer / reopen'), ('nothing / always', 'joint answer / reopen'),
               ('joint answer / never', 'nothing / never'), ('nothing / if agreed', 'nothing / never'), ('joint answer / reopen', 'joint answer / never')]


class Setting(ct.Structure):
    _fields_ = [(k, ct.c_int) for k in ('middle', 'reopen', 'known', 'different', 'price', 'start', 'ties')] + [('hands', ct.c_int * 3), ('together', ct.c_int), ('choose', ct.c_int)]


class Count(ct.Structure):
    _fields_ = [(k, U) for k in ('n', 'different', 'wrong', 'wrong_different', 'before', 'before_different')] + [('off_n', U * 6), ('off_wrong', U * 6), ('pair_n', U * PAIRS), ('pair_wrong', U * PAIRS)] + \
        [(k, U * EV) for k in ('answers', 'names')] + [(k, U * 2) for k in ('agree', 'agree_off', 'reopened')] + [('names_changed', U), ('circuits_changed', U), ('left_n', U * 49), ('left_wrong', U * 49)]


def looking_orders():
    """the same 400 pairs of looking orders as ../natural-agreement"""
    out = []
    for seed, n in ((4242, 100), (4243, 300)):
        rng = random.Random(seed)
        for _ in range(n):
            a, b = [], []
            for k in (0, 16):
                a += rng.sample(range(k, k + 16), 16)
                b += rng.sample(range(k, k + 16), 16)
            out.append((a, b))
    return out


@cache
def build():
    lib = Path(tempfile.mkdtemp()) / 'engine.so'
    subprocess.run(['gcc', '-O3', '-march=native', '-fopenmp', '-shared', '-fPIC', '-o', str(lib), str(HERE / 'engine.c')], check=True)
    lib = ct.CDLL(str(lib))
    lib.init()
    assert (lib.countsize(), lib.settingsize()) == (ct.sizeof(Count), ct.sizeof(Setting))
    lib.setlooks((ct.c_int * (PAIRS * 64))(*[q for a, b in looking_orders() for q in a + b]))
    lib.many.argtypes, lib.many.restype = [ct.POINTER(Setting), U, ct.c_int64, ct.c_int64, ct.POINTER(Count)], None
    lib.trace.restype = None
    return lib


def setting(way, options):
    o = OPTIONS | options
    return Setting(*WAYS[way], o['known'], o['different'], o['price'], o['start'], o['ties'], (ct.c_int * 3)(*o['hands']), o['together'], o['choose'])


def many(way, runs, options):
    t = Count()
    build().many(ct.byref(setting(way, options)), SEED, 0, runs, ct.byref(t))
    return {k: getattr(t, k) if kind is U else list(getattr(t, k)) for k, kind in Count._fields_}


def save(name, columns, rows):
    with (OUT / (name + '.csv')).open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns.split())
        w.writerows(rows)


def pct(x, n, digits=4):
    return round(100 * x / n, digits) if n else ''


def over_pairs(t):
    return [100 * w / n for w, n in zip(t['pair_wrong'], t['pair_n'])]


def se(v):
    return stdev(v) / len(v) ** .5


def tables(done):
    rows, effects, wide = [], [], []
    for s, ways in done.items():
        for w, t in ways.items():
            rows.append([s, w, t['different'], pct(t['wrong_different'], t['different']), round(se(over_pairs(t)), 4), pct(t['before_different'], t['different']),
                         *[x for i in (0, 1) for x in (pct(t['agree'][i], t['n']), pct(t['agree_off'][i], t['agree'][i]), pct(t['reopened'][i], t['n']))],
                         round(t['circuits_changed'] / t['n'], 4), round(t['names_changed'] / t['n'], 4)])
        for x, y in DIFFERENCES:
            d = [p - q for p, q in zip(over_pairs(ways[x]), over_pairs(ways[y]))]
            effects.append([s, x, y, round(mean(d), 4), round(se(d), 4), sum(v < 0 for v in d), sum(v > 0 for v in d)])
        wide += [[s, i, n, *[t['pair_wrong'][i] for t in ways.values()]] for i, n in enumerate(ways['nothing / never']['pair_n'])]
    save('conditions', 'setting way runs errors_left_pct standard_error_over_pairs before_the_last_joint_answer_pct agree_1_pct of_them_names_off_1_pct reopened_1_pct agree_2_pct '
         'of_them_names_off_2_pct reopened_2_pct circuit_changes_per_run name_changes_per_run', rows)
    save('effects', 'setting way minus mean_points standard_error pairs_below_zero pairs_above_zero', effects)
    save('pairs', 'setting pair runs ' + ' '.join('wrong_' + w.replace(' / ', '_').replace(' ', '_') for w in WAYS), wide)
    save('mismatch', 'setting way names_off runs errors_left_pct', [[s, w, i, t['off_n'][i], pct(t['off_wrong'][i], t['off_n'][i])] for s in (MAIN, TWICE) for w, t in done[s].items() for i in range(6)])
    names = ['start'] + [f'hand {i}' for i in range(1, 7)] + ['middle 1 question', 'middle 1 brought into line'] + [f'hand {i}' for i in range(7, 13)] + \
        ['middle 2 question', 'middle 2 brought into line'] + [f'hand {i}' for i in range(13, 17)] + ['last joint answer']
    save('course', 'setting way step what wrong_answers_of_32 names_right_pct',
         [[s, w, i, x, round(t['answers'][i] / 2 / t['n'], 4), pct(t['names'][i], 2 * t['n'])] for s in (MAIN, TWICE) for w, t in done[s].items() for i, x in enumerate(names)])
    save('dictionaries', 'setting way dictionaries_left runs errors_left_pct',
         [[s, w, k, n, pct(t['left_wrong'][k], n)] for s in done if 'together' in s for w, t in done[s].items() for k, n in enumerate(t['left_n']) if n])


def best():
    """after all 32 answers, always taking the likeliest pair of answer sheets"""
    s, rename = (ct.c_uint32 * 480)(), (ct.c_uint16 * (48 * 480))()
    build().tables(s, rename)
    rows = []
    for name, group in (('known', range(1)), ('any of the 48', range(48)), ('different', range(1, 48))):
        seen = defaultdict(Counter)
        for g in group:
            for j in range(480):
                a, b = s[j], s[rename[g * 480 + j]]
                seen[a & 0xFFFF, b & 0xFFFF0000][a, b] += 1
        total = 480 * len(group)
        rows.append([name, pct(total - sum(max(c.values()) for c in seen.values()), total), pct(sum(sum(c.values()) for c in seen.values() if len(c) == 1), total)])
    save('best', 'names errors_left_pct settled_pct', rows)


def logs(main=40, other=12):
    """full logs of a few runs of everything, for check.py"""
    rng, runs, steps = random.Random(77), [], []
    s, rename = (ct.c_uint32 * 480)(), (ct.c_uint16 * (48 * 480))()
    build().tables(s, rename)
    for name, (_, options) in SETTINGS.items():
        o = OPTIONS | options
        for way in WAYS:
            for _ in range(main if name == MAIN else other):
                w, a, b = (rng.randrange(480) for _ in range(3))
                g = rng.randrange(48) if o['different'] else 0
                ga, gb = (rng.randrange(48), rng.randrange(48)) if o['start'] else (0, 0)
                pair, n = rng.randrange(PAIRS), sum(o['hands']) + 3 + 2 * (WAYS[way][0] > 0)
                log = (ct.c_int * (7 * EV))()
                build().trace(ct.byref(setting(way, options)), w, a, b, g, ga, gb, pair, log)
                last = log[7 * (n - 1):7 * n]
                runs.append([len(runs), name, way, pair, w, a, b, g, ga, gb, int(s[last[3]] != s[w] or s[last[4]] != s[rename[g * 480 + w]])])
                steps += [[len(runs) - 1, *log[7 * i:7 * i + 7]] for i in range(n)]
    save('runs', 'id setting way looks true_circuit first_a first_b true_dictionary first_dictionary_a first_dictionary_b wrong_at_the_end', runs)
    save('steps', 'id why question answer circuit_a circuit_b dictionary_a dictionary_b', steps)


def recount(main=60, other=15):
    """what the engine counts in the first few runs, for check.py to count again"""
    rows = []
    for name, (_, options) in SETTINGS.items():
        for way in WAYS:
            t = many(way, main if name in (MAIN, TWICE) else other, options)
            rows.append([name, way, t['n'], t['wrong'], t['different'], t['wrong_different'], t['agree'][0], t['agree_off'][0], t['agree'][1], t['agree_off'][1]])
    save('recount', 'setting way runs wrong different wrong_different agree_1 names_off_1 agree_2 names_off_2', rows)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    t0 = time.time()
    logs()
    recount()
    best()
    known = SETTINGS[KNOWN][1]
    assert all(many(w, 100_000, known)[k] == many(w, 100_000, known | dict(together=3))[k] for w in WAYS for k in ('wrong', 'pair_wrong', 'agree', 'reopened', 'answers'))
    print('when both know the names are the same, seeing a place together changes nothing', flush=True)
    done = {}
    for name, (runs, options) in SETTINGS.items():
        done[name] = {w: many(w, runs, options) for w in WAYS}
        print(f'{time.time() - t0:5.0f} s  {name}:', '  '.join(f"{w} {100 * t['wrong_different'] / t['different']:.2f}" for w, t in done[name].items()), flush=True)
    tables(done)
