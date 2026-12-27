"""Pythagorean Comma: twelve people regrouped by the remainder after dividing by m; what is kept, lost and made, and what happens when all twelve check.
Python 3.10+ standard library and gcc with OpenMP. Rewrites results/.
    python run.py"""
import csv
import ctypes as ct
import itertools
import json
import random
import subprocess
import tempfile
from functools import cache
from pathlib import Path
from statistics import mean, stdev

HERE = Path(__file__).resolve().parent
OUT = HERE / 'results'
D, P, S, T, NAMES = ct.c_double, 12, 10, 97, 'ABCDEFGHIJKL'
SONG = [[4, 2, 2, 4, 2, 3, 4, 2, 2, 3, 2, 3], [4, 2, 2, 4, 2, 2, 3, 2, 2, 2, 2, 2], [2] * 12]    # solos of A..L in the three sections
ONE, ZERO = [1] * 12, [0] * 12
GROUPS = [n // 3 for n in range(12)]
MOD = {m: [n % m for n in range(12)] for m in range(1, 13)}
REGROUP = {**{f'mod {m}': MOD[m] for m in MOD}, 'mod 7, F with G': [5 if n == 6 else n % 7 for n in range(12)], 'quotient by 7': [n // 7 for n in range(12)]}
SHARE = {1: 'answers', 2: 'views only'}
WORLDS = {                                           # what the groups do first, and the world
    '480 circuits, one question each': ([ONE], dict()),
    '480 circuits, song section 1': ([SONG[0]], dict()),
    '1200 circuits, song section 1': ([SONG[0]], dict(ni=5)),
    '2520 circuits, song section 1': ([SONG[0]], dict(ni=6)),
    '96 facts, one question each': ([ONE], dict(ni=5, facts=1)),
    '96 facts, song sections 1 and 2': (SONG[:2], dict(ni=5, facts=1))}
MAIN = '480 circuits, one question each'


class Cfg(ct.Structure):
    _fields_ = [('world', ct.c_int), ('nsec', ct.c_int), ('part', (ct.c_int * P) * S), ('call', ct.c_int * S), ('count', (ct.c_int * P) * S), ('hear', ct.c_int), ('start', ct.c_int),
                ('mark', ct.c_int), ('checks', ct.c_int), ('pick', ct.c_int), ('right', D), ('odd', D)]


class Out(ct.Structure):
    _fields_ = [('n', D), ('err', D * (S + 1)), ('perfect', D * (S + 1)), ('split', D * (S + 1)), ('cat', (D * 5) * P)] + \
        [(k, D) for k in 'allright allwrong some gone none born own got made wown wmade blind0 found spread'.split()] + [('cerr', D * T), ('cperfect', D * T), ('csplit', D * T)]


@cache
def build():
    with tempfile.TemporaryDirectory() as directory:
        lib = Path(directory) / 'engine.so'
        subprocess.run(['gcc', '-O3', '-march=native', '-fopenmp', '-shared', '-fPIC', '-o', str(lib), str(HERE / 'engine.c')], check=True)
        lib = ct.CDLL(str(lib))
    if (lib.cfgsize(), lib.outsize()) != (ct.sizeof(Cfg), ct.sizeof(Out)):
        raise RuntimeError('Unexpected C structure size')
    return lib


NOW = [None]


def cfg(parts, call, count, ni=4, facts=0, hear=0, start=1, mark=-1, checks=0, pick=0, right=.7, odd=.1):
    if NOW[0] != ni:
        build().init(ni)
        NOW[0] = ni
    pad = lambda rows, z: list(rows) + [z] * (S - len(parts))
    grid = lambda rows: ((ct.c_int * P) * S)(*[(ct.c_int * P)(*x) for x in pad(rows, ZERO)])
    return Cfg(facts, len(parts), grid(parts), (ct.c_int * S)(*pad(call, 0)), grid(count), hear, start, mark, checks, pick, right, odd)


def measure(parts, call, count, n=40000, reps=8, seed=901, **kw):
    """means and standard errors of everything the engine measures"""
    c, got = cfg(parts, call, count, **kw), []
    for r in range(reps):
        o = Out()
        build().sweep(ct.byref(c), ct.c_long(n // reps), ct.c_uint64(seed + r), ct.byref(o))
        got.append({k: ([x / o.n for x in v] if k in ('err', 'perfect', 'split', 'cerr', 'cperfect', 'csplit') else
                        [sum(v[p][i] for p in range(P)) / o.n / P for i in range(5)] if k == 'cat' else v / o.n) for k, _ in Out._fields_ if k != 'n' for v in [getattr(o, k)]})
    fold = lambda f, k: [f(x) for x in zip(*(g[k] for g in got))] if isinstance(got[0][k], list) else f([g[k] for g in got])
    return {k: fold(mean, k) for k in got[0]}, {k: fold(lambda x: stdev(x) / reps ** .5, k) for k in got[0]}


def regroup(setting, unit, share, **kw):
    first, world = WORLDS[setting]
    return measure([GROUPS] * len(first) + [unit], [1] * len(first) + [share], first + [ZERO], mark=len(first), **world, **kw)


def save(name, columns, rows):
    with (OUT / (name + '.csv')).open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns.split())
        w.writerows([round(x, 4) if isinstance(x, float) else x for x in r] for r in rows)
    print(name, flush=True)


# ---- the shape of the regroupings, exactly
def blocks(unit):
    return [[n for n in range(12) if unit[n] == u] for u in sorted(set(unit))]


def pool(has, unit):
    new = [0] * 12
    for b in blocks(unit):
        both = 0
        for n in b:
            both |= has[n]
        for n in b:
            new[n] = both
    return new


def steps(unit, limit=30):
    """groups, regrouping, groups, ... until everyone has what everyone knew; None if never"""
    has = [1 << n for n in range(12)]
    for step in range(1, limit + 1):
        has = pool(has, GROUPS if step % 2 else unit)
        if all(h == 4095 for h in has):
            return step


def pairings():
    """every way to make five pairs across groups and leave two people alone"""
    def grow(left, pairs):
        if len(pairs) == 5:
            yield pairs
            return
        for i, a in enumerate(left):
            if pairs and a <= pairs[-1][0]:
                continue
            for b in left[i + 1:]:
                if a // 3 != b // 3:
                    yield from grow([x for x in left if x not in (a, b)], pairs + [(a, b)])
    return grow(list(range(12)), [])


def structure():
    rows, start = [], [1 << n for n in range(12)]
    for name, unit in REGROUP.items():
        rows.append([name, ' '.join(''.join(NAMES[n] for n in b) for b in blocks(unit)), steps(unit), int(pool(pool(start, GROUPS), unit) == pool(pool(start, unit), GROUPS))])
    save('structure', 'regrouping units steps_until_all_have_all same_in_either_order', rows)
    known, count = {}, {}
    for pairs in pairings():
        key = tuple(sorted((a // 3, b // 3) for a, b in pairs))
        if key not in known:
            unit = list(range(20, 32))
            for i, (a, b) in enumerate(pairs):
                unit[a] = unit[b] = i
            known[key] = steps(unit)
        count[known[key]] = count.get(known[key], 0) + 1
    save('pairings', 'steps_until_all_have_all ways', [[k or 'never', v] for k, v in sorted(count.items(), key=lambda x: x[0] or 99)])
    rows = []
    stacks = {'groups': [GROUPS], 'columns': [MOD[3]], 'mod 7': [MOD[7]], 'groups + columns': [GROUPS, MOD[3]], 'groups + columns + mod 7': [GROUPS, MOD[3], MOD[7]]}
    for name, units in stacks.items():               # a unit's voice only tells whether anybody in it is off
        masks, heard = [sum(1 << n for n in b) for u in units for b in blocks(u)], {}
        for off in range(1, 4096):
            heard.setdefault(tuple(bool(off & m) for m in masks), []).append(off)
        for k in (1, 2, 3):
            mine = [len(v) == 1 for v in heard.values() for off in v if off.bit_count() == k]
            rows.append([name, k, 100 * mean(mine)])
    save('voices', 'structures people_off identified_pct', rows)


# ---- the worlds
def outcomes():
    rows, curves = [], []
    for setting, (first, world) in WORLDS.items():
        facts, i = world.get('facts', 0), len(first)
        for share in SHARE:
            for name, unit in REGROUP.items():
                if (facts and name not in ('mod 1', 'mod 3', 'mod 7', 'mod 12')) or (setting != MAIN and name not in list(REGROUP)[:12]):
                    continue
                big = setting == MAIN and share == 1 and name in ('mod 1', 'mod 3', 'mod 5', 'mod 7')
                n = 40000 if facts else 400000 if big else {4: 160000, 5: 64000, 6: 32000}[world.get('ni', 4)]
                m, e = regroup(setting, unit, share, checks=96 if facts else 12, n=n)
                places = {4: 48, 5: 96, 6: 192}[world.get('ni', 4)]
                rows.append([setting, SHARE[share], name, n, m['err'][i], m['err'][i + 1], e['err'][i + 1], m['some'], m['gone'], e['gone'], places - m['wown'], m['wmade'], e['wmade'],
                             m['allwrong'], m['cat'][3], m['split'][i + 1], m['csplit'][0], m['cerr'][7], e['cerr'][7], 100 * m['cperfect'][7]])
                curves += [[setting, SHARE[share], 'disagreement', name, t, m['cerr'][t], e['cerr'][t], m['csplit'][t]] for t in range(97 if facts else 13)]
    save('outcomes', 'setting shared regrouping runs wrong_before wrong_after wrong_after_se someone_right_before gone gone_se nobody_sure_before made_sure made_sure_se '
         'whole_unit_wrong whole_unit_wrong_made_right split_inside_group split_among_twelve wrong_after_7_checks wrong_after_7_checks_se all_twelve_right_after_7_checks_pct', rows)
    for setting, n in (('480 circuits, one question each', 80000), ('480 circuits, song section 1', 80000), ('1200 circuits, song section 1', 24000)):
        for name in ('mod 1', 'mod 3', 'mod 4', 'mod 5', 'mod 7', 'mod 12'):
            m, e = regroup(setting, REGROUP[name], 1, checks=12, pick=1, n=n)
            curves += [[setting, 'answers', 'disagreement, else what divides the candidates best', name, t, m['cerr'][t], e['cerr'][t], m['csplit'][t]] for t in range(13)]
    save('checks', 'setting shared how_the_place_is_chosen regrouping checks wrong standard_error split_among_twelve', curves)


PAIRING_DRAWS = 400


def sample_pairings(k):
    """Draw with replacement. Pair and unit order are irrelevant to grouping identity."""
    g, units = random.Random(5), []
    while len(units) < k:
        q = list(range(12))
        g.shuffle(q)
        if all(q[2 * i] // 3 != q[2 * i + 1] // 3 for i in range(5)):
            units.append([min(q.index(n) // 2, 5) + (q.index(n) == 11) for n in range(12)])
    return units


def other_pairs(k=PAIRING_DRAWS):
    units, rows = sample_pairings(k), []
    for setting, n in (('480 circuits, one question each', 1000), ('480 circuits, song section 1', 1000), ('1200 circuits, song section 1', 240)):
        got = []
        for i, unit in enumerate(units):
            m, _ = regroup(setting, unit, 1, checks=7, n=n, reps=2, seed=5000 + 2 * i)
            got.append([m['err'][2], m['gone'], m['wmade'], m['cerr'][7]])
        rows.append([setting, 'other pairings', k * n, *[f(x) for x in zip(*got) for f in (mean, lambda x: stdev(x) / k ** .5)]])
        m, e = regroup(setting, MOD[7], 1, checks=7, n=k * n, seed=77)
        rows.append([setting, 'mod 7', k * n, *[x for a, b in ((m['err'][2], e['err'][2]), (m['gone'], e['gone']), (m['wmade'], e['wmade']), (m['cerr'][7], e['cerr'][7])) for x in (a, b)]])
    save('other_pairs', 'setting pairing runs wrong_after wrong_after_se gone gone_se made_sure made_sure_se wrong_after_7_checks wrong_after_7_checks_se', rows)


def song():
    facts, rows = dict(ni=5, facts=1), []
    for world, kw in (('480 circuits, the unit hears', {}), ('96 facts, all twelve hear', dict(hear=1, **facts))):
        for name, unit in {'groups': GROUPS, **{f'mod {m}': MOD[m] for m in MOD}}.items():
            m, e = measure([GROUPS, GROUPS, unit], [1, 1, int(name == 'groups')], SONG, n=80000, **kw)
            rows.append([world, name, m['err'][3], e['err'][3], 100 * m['perfect'][3]])
    save('song', 'world third_section wrong_after_3 standard_error all_twelve_right_pct', rows)
    unit, rows = {'R': GROUPS, 'C': MOD[3], 'S': MOD[7]}, []
    for world, kw in (('480 circuits, the unit hears', {}), ('96 facts, the unit hears', facts)):
        for order in itertools.product('RCS', repeat=3):
            m, e = measure([unit[x] for x in order], [1] * 3, SONG, n=24000, **kw)
            rows.append([world, ''.join(order), m['err'][3], e['err'][3]])
    save('orders', 'world sections wrong_after_3 standard_error', rows)
    rows = []
    for setting in ('480 circuits, song section 1', '96 facts, song sections 1 and 2'):
        first, kw = WORLDS[setting]
        for share in SHARE:
            for name in ('mod 1', 'mod 3', 'mod 7', 'mod 7, F with G', 'quotient by 7'):
                m, _ = measure([GROUPS] * len(first) + [REGROUP[name], GROUPS] * 4, [1] * len(first) + [share] * 8, first + [ZERO] * 8, **kw)
                rows.append([setting, SHARE[share], name, *m['err'][len(first):len(first) + 9]])
    save('in_turn', 'setting shared regrouping before ' + ' '.join(f'step_{i}' for i in range(1, 9)), rows)


def runs(n=160):
    g, rows = random.Random(12), []
    for i in range(n):
        facts, k = g.choice([0, 0, 0, 1]), g.choice([1, 2, 2, 3])
        s = dict(ni=g.choice([4, 5]) if facts else 4, facts=facts, parts=[g.choice([GROUPS, GROUPS, MOD[3], MOD[7], g.choice(list(REGROUP.values()))]) for _ in range(k)], call=[g.choice([0, 1, 1, 2]) for _ in range(k)],
                 count=[g.choice([ZERO, ONE, *SONG]) for _ in range(k)], hear=g.choice([0, 0, 1]), start=1, right=.7, odd=.1, mark=g.randrange(-1, k), checks=g.choice([7, 12]), pick=g.choice([0, 0, 1]))
        c, o, buf, seed = cfg(**s), Out(), (ct.c_int * (17 * 900))(), g.getrandbits(60)
        lines = build().trace(ct.byref(c), ct.c_uint64(seed), ct.byref(o), buf)
        size = {'err': k + 1, 'perfect': k + 1, 'split': k + 1, 'cerr': s['checks'] + 1, 'cperfect': s['checks'] + 1, 'csplit': s['checks'] + 1}
        got = {f: [round(x, 9) for x in (list(v)[:size[f]] if f in size else [x for p in v for x in p] if f == 'cat' else [v])] for f, _ in Out._fields_ if f != 'n' for v in [getattr(o, f)]}
        rows.append([i, json.dumps({**s, 'seed': seed}), ';'.join(' '.join(map(str, buf[j * 17:j * 17 + 17])) for j in range(lines)), json.dumps(got)])
    save('runs', 'run settings steps measured', rows)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    structure()
    runs()
    outcomes()
    other_pairs()
    song()
