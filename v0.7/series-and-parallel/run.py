"""Series and Parallel: two people, the speaking order of mutual-blindness, and four things to do at the two places in the middle.
Python 3.10+ standard library and gcc with OpenMP. Rewrites results/.
    python run.py"""
import csv
import ctypes as ct
import json
import random
import subprocess
import tempfile
from functools import cache
from pathlib import Path
from statistics import mean, stdev

HERE = Path(__file__).resolve().parent
OUT = HERE / 'results'
EV, U, STEP = 24, ct.c_uint64, 121                       # one in 121 of all pairs of first beliefs, as in mutual-blindness
WHY = ('differ', 'reopen', 'habit', 'together')
# what happens in a run is a list of events: (what, who, kind)
ASK, REOPEN, TOGETHER, TOGETHER_RANGE, AB = range(5)
SECTIONS = ('ABABAB', 'BABABA', 'ABAB')
KINDS = ('ab', 'ab_reopen', 'question', 'together', 'ab+2', 'ab_reopen+2')              # 1, 2, 3, 4, 1+, 2+
VARIANTS = (('ab+2', 'after'), ('ab_reopen+2', 'after'), ('ab+2', 'b_first'), ('ab_reopen+2', 'b_first'), ('question', 'b_first'), ('together', 'own_range'), ('together', 'own_range_b_first'))


def plan(kind, swap=0, variant=''):
    own, events = {'A': 0, 'B': 1}, []                                                  # 0 what comes out, 1 can an inner change flip it
    askers, reopen = ('BA' if 'b_first' in variant else 'AB'), False
    for s, speakers in enumerate(SECTIONS):
        for x in speakers:
            events.append((REOPEN if reopen else ASK, x, own[x] ^ (swap and s == 1)))
            reopen = False
        if s == 2:
            break
        x, again = askers[s], 'reopen' in kind
        if kind == 'together':
            events.append((TOGETHER_RANGE if 'own_range' in variant else TOGETHER, x, own[x]))
        elif kind == 'question':
            events.append((ASK, x, own[x]))
        elif '+2' not in kind:
            events.append((AB, 'AB', 0))
            reopen = again
        elif variant == 'after':
            events += [(AB, 'AB', 0), (REOPEN if again else ASK, x, own[x])]
        else:
            events += [(ASK, x, own[x]), (AB, 'AB', 0)]
            reopen = again
    return events + [(AB, 'AB', 0)]


def labels(kind, swap=0, variant=''):
    """a name for every point of the course: the start, the hands 1-16, what happens in the middle, the last AB"""
    out, hand, middle = ['start'], 0, 0
    size = len(plan(kind, swap, variant)) - 17                                           # events that are neither one of the 16 hands nor the last AB
    for s, speakers in enumerate(SECTIONS):
        for _ in speakers:
            hand += 1
            out.append(f'hand {hand}')
        if s < 2:
            for what, _, _ in plan(kind, swap, variant)[len(out) - 1:len(out) - 1 + size // 2]:
                out.append(f'middle {s + 1} ' + ('AB' if what == AB else 'question'))
    return out + ['last AB']


class Plan(ct.Structure):
    _fields_ = [('n', ct.c_int)] + [(k, ct.c_int * EV) for k in ('what', 'who', 'kind')]


class Acc(ct.Structure):
    _fields_ = [('n', U), ('perfect', U)] + [(k, U * EV) for k in ('both', 'one', 'none', 'differ')] + [('why', (U * 5) * EV), ('hit', U * EV), ('hit2', U * EV)]


@cache
def build():
    with tempfile.TemporaryDirectory() as directory:
        lib = Path(directory) / 'engine.so'
        subprocess.run(['gcc', '-O3', '-march=native', '-fopenmp', '-shared', '-fPIC', '-o', str(lib), str(HERE / 'engine.c')], check=True)
        lib = ct.CDLL(str(lib))
    lib.init()
    if (lib.accsize(), lib.plansize()) != (ct.sizeof(Acc), ct.sizeof(Plan)):
        raise RuntimeError('Unexpected C structure size')
    return lib


def looking_orders():
    """the 100 pairs of mutual-blindness, then 300 new ones; each pair also gets one order that the two share"""
    out = []
    for seed, n in ((4242, 100), (4243, 300)):
        rng = random.Random(seed)
        for _ in range(n):
            a, b = [], []
            for k in (0, 16):
                a += rng.sample(range(k, k + 16), 16)
                b += rng.sample(range(k, k + 16), 16)
            out.append((a, b))
    rng = random.Random(855)
    return [(a, b, rng.sample(range(32), 32)) for a, b in out]


LOOKS = looking_orders()


def set_looks(i):
    build().setord((ct.c_int * 96)(*[q for order in LOOKS[i] for q in order]))


def cplan(events):
    c = Plan(len(events))
    for i, (what, who, kind) in enumerate(events):
        c.what[i], c.who[i], c.kind[i] = what, int(who == 'B'), int(kind)
    return c


def sweep(c, step=STEP):
    a = Acc()
    build().sweep(ct.byref(c), step, ct.byref(a))
    return a


def save(name, columns, rows):
    with (OUT / (name + '.csv')).open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns.split())
        w.writerows(rows)


MAIN = [(k, '', s) for k in KINDS for s in (0, 1)]
CHECKS = [(k, v, s) for k, v in VARIANTS for s in (0, 1)]


def title(kind, variant, swap):
    return '/'.join([kind] + [variant] * bool(variant) + ['swap'] * swap)


def measure(conditions, pairs, step=STEP):
    """per condition: errors left (%) for every pair of looking orders, and the totals of everything the engine counts"""
    pairs = tuple(pairs)
    left, total = {}, {}
    for c in conditions:
        built, left[c], add = cplan(plan(c[0], c[2], c[1])), [], None
        for i in pairs:
            set_looks(i)
            a = sweep(built, step)
            left[c].append(100 * (a.n - a.perfect) / a.n)
            v = {f: (getattr(a, f) if t is U else [list(x) for x in getattr(a, f)] if f == 'why' else list(getattr(a, f))) for f, t in Acc._fields_}
            add = v if add is None else {f: (add[f] + v[f] if isinstance(v[f], int) else [[x + y for x, y in zip(p, q)] for p, q in zip(add[f], v[f])] if f == 'why' else [x + y for x, y in zip(add[f], v[f])]) for f in v}
        total[c] = add
        print(title(*c), f'errors left {mean(left[c]):.2f}%', flush=True)
    return left, total, pairs


def tables(name, left, total, pairs):
    rows, course, middle = [], [], []
    for c, t in total.items():
        n, names = t['n'], labels(c[0], c[2], c[1])
        asked = sum(e[0] != AB for e in plan(c[0], c[2], c[1]))
        rows.append([title(*c), asked, len(left[c]), n, round(100 * (n - t['perfect']) / n, 4), round(stdev(left[c]) / len(left[c]) ** .5, 4) if len(left[c]) > 1 else '', round(t['none'][len(names) - 1] / n, 4)])
        for i, x in enumerate(names):
            course.append([title(*c), i, x, *[round(t[f][i] / n, 4) for f in ('both', 'one', 'none')], round(100 * t['differ'][i] / n, 4)])
            if x.startswith('middle') and x.endswith('question'):
                middle.append([title(*c), x.split()[1], *[round(100 * v / n, 4) for v in t['why'][i][:4]], round(100 * (t['hit'][i] - t['hit2'][i]) / n, 4), round(100 * t['hit2'][i] / n, 4)])
    save('conditions' + name, 'condition questions pairs_of_looking_orders cases errors_left_pct standard_error_over_pairs both_wrong_at_the_end', rows)
    save('course' + name, 'condition step what both_right one_wrong both_wrong answers_differ_pct', course)
    save('middle' + name, 'condition place where_answers_differ_pct after_reopening_pct by_looking_order_pct asked_together_pct one_was_wrong_pct both_were_wrong_pct', middle)
    save('pairs' + name, 'pair ' + ' '.join(title(*c) for c in total), [[pair, *[round(left[c][i], 5) for c in total]] for i, pair in enumerate(pairs)])


def steps(per=40):
    """full logs of a few runs of every condition, for check.py"""
    rng, rows = random.Random(31), []
    for c in MAIN + CHECKS:
        events = plan(c[0], c[2], c[1])
        for i in range(per):
            look, w, a0, b0 = rng.randrange(len(LOOKS)), *[rng.randrange(480) for _ in range(3)]
            set_looks(look)
            log = (ct.c_int * (5 * EV))()
            build().trace(ct.byref(cplan(events)), w, a0, b0, log)
            for e, (what, who, kind) in enumerate(events):
                why, q, v, a, b = log[5 * e:5 * e + 5]
                rows.append([title(*c), i, look, w, a0, b0, who, *(['', '', '', ''] if what == AB else [('look', 'poke')[q > 15], WHY[why], q, v]), a, b])
    save('steps', 'condition run looks true_circuit first_a first_b speaker kind why question answer head_a head_b', rows)
    save('looks', 'id a b shared', [[i, *[' '.join(map(str, o)) for o in x]] for i, x in enumerate(LOOKS)])


def totals(step=30011):
    """everything the engine counts on a small set of cases, for check.py to count again"""
    rows = []
    for i, c in enumerate(MAIN + CHECKS):
        look = i * 17 % len(LOOKS)
        set_looks(look)
        a = sweep(cplan(plan(c[0], c[2], c[1])), step)
        rows.append([title(*c), look, step, json.dumps({f: getattr(a, f) if t is U else [list(x) for x in getattr(a, f)] if f == 'why' else list(getattr(a, f)) for f, t in Acc._fields_})])
    save('totals', 'condition looks step counted', rows)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    steps()
    totals()
    tables('', *measure(MAIN, range(100)))
    tables('_new_pairs', *measure(MAIN, range(100, 400)))
    tables('_other_choices', *measure(CHECKS, range(100)))
