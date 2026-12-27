"""Mutual Blindness: one fixed speaking order, three projections of the same state.
Python 3.10+ standard library and gcc with OpenMP. Rewrites results/ (about ten minutes on two cores).
    python run.py"""
import csv
import ctypes as ct
import random
import subprocess
import sys
import tempfile
from functools import cache
from collections import Counter
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent.parent / 'v0.6' / 'memory'))
from bits import ALL, R, keep

OUT = HERE / 'results'
ANSWERS = [tuple(r[:32]) for r in R]
ORDER, NO_REVERSAL = 'ABABABBABABAABAB', 'ABABABABABABABAB'
LABELS = ['start'] + [x for s, n in (('ABABAB', 1), ('BABABA', 2), ('ABAB', 3)) for x in [*s, 'AB']]
# operators: own | swap2 (swapped in section two only) | swap_both (swapped, then each does both) | free (own first, borrow only if needed)
OPS = {'own': 0, 'swap2': 1, 'swap_both': 2, 'free': 3}
# after AB: stay | reopen (once after each AB, fits the record) | reopen_blind (record ignored) | reopen_always | agree_only (hands 7 and 13, if the two agree)
AFTER = {'stay': 0, 'reopen': 1, 'reopen_blind': 2, 'reopen_always': 3, 'agree_only': 4}
AFTER2 = {'stay': 0, 'reopen': 1, 'reopen_blind': 2, 'agree_only': 3}       # numbering used by world.c
CONDITIONS = [('own', 'stay', ORDER, 7), ('swap2', 'stay', ORDER, 7), ('swap_both', 'stay', ORDER, 7), ('free', 'stay', ORDER, 7),
              ('own', 'reopen', ORDER, 7), ('swap_both', 'reopen', ORDER, 7), ('free', 'reopen', ORDER, 7), ('own', 'reopen_blind', ORDER, 7),
              ('own', 'stay', ORDER, 4), ('own', 'agree_only', ORDER, 4), ('own', 'reopen', NO_REVERSAL, 7), ('own', 'stay', NO_REVERSAL, 7),
              ('own', 'reopen_always', ORDER, 7)]
PAIRED = [('own', 'stay', 7), ('swap2', 'stay', 7), ('swap_both', 'stay', 7), ('own', 'reopen', 7), ('swap2', 'reopen', 7), ('swap_both', 'reopen', 7),
          ('own', 'reopen_blind', 7), ('own', 'stay', 4), ('own', 'agree_only', 4)]


class Cond(ct.Structure):
    _fields_ = [(k, ct.c_int) for k in 'speakers ops after ab look tie one skipconst abrule oddops hfo useord'.split()]


U = ct.c_uint64


class Acc(ct.Structure):
    _fields_ = [('n', U), ('perfect', U)] + [(k, U * 20) for k in 'both one none two zany zall'.split()] + \
        [('partner', U * 16), ('kind', (U * 3) * 16), ('hit', U * 16), ('hit2', U * 16)] + \
        [(k, U) for k in 'nz zbits zright zfull newRc newRb newWc newWb beyRc beyRb beyWc beyWb'.split()] + [('src', U * 5)] + \
        [(k, U) for k in 'more same less perf1 right1 kept'.split()] + [('sec2', U * 7)] + [(k, U) for k in 'finboth abnewR abnewW abn lostb'.split()]


def build(source, name, *flags):
    with tempfile.TemporaryDirectory() as directory:
        lib = Path(directory) / (name + '.so')
        subprocess.run(['gcc', '-O3', '-march=native', '-fopenmp', '-shared', '-fPIC', *flags, '-o', str(lib), str(HERE / source)], check=True)
        lib = ct.CDLL(str(lib))
    lib.init()
    return lib


def save(name, columns, rows):
    with (OUT / (name + '.csv')).open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns.split())
        w.writerows(rows)


def bits(order):
    return sum((x == 'B') << i for i, x in enumerate(order))


def cond(ops, after, order, ab, look=0, tie=0, useord=1):
    return Cond(bits(order), OPS[ops], AFTER[after], ab, look, tie, 0, 1, 0, 0, 0, useord)


def name(ops, after, order, ab):
    return '/'.join([ops, after] + ['ab_only_at_end'] * (ab == 4) + ['no_reversal'] * (order == NO_REVERSAL))


@cache
def engine():
    lib = build('engine.c', 'engine')
    expected = [sum(v << q for q, v in enumerate(a)) for a in ANSWERS]
    if list((ct.c_uint32 * 480).in_dll(lib, 'S')) != expected or lib.accsize() != ct.sizeof(Acc):
        raise RuntimeError('C answer table or accumulator layout mismatch')
    return lib


def looking_orders(n=100):
    rng, out = random.Random(4242), []
    for _ in range(n):
        a, b = [], []
        for k in (0, 16):
            a += rng.sample(range(k, k + 16), 16)
            b += rng.sample(range(k, k + 16), 16)
        out.append((a, b))
    return out


LOOKS = looking_orders()


def set_looks(i):
    a, b = LOOKS[i]
    engine().setord((ct.c_int * 64)(*a, *b))


def sweep(c, step):
    a = Acc()
    engine().sweep(ct.byref(c), step, ct.byref(a))
    return a


# 1. Main conditions. 100 random pairs of looking orders, 1 in 121 of all pairs of first beliefs, every true circuit.
def main_conditions():
    rows, course, borrowed = [], [], []
    for c in CONDITIONS:
        s = Counter()
        for i in range(len(LOOKS)):
            set_looks(i)
            a = sweep(cond(*c), 121)
            for f, _ in Acc._fields_:
                v = getattr(a, f)
                if isinstance(v, int):
                    s[f] += v
                elif f != 'kind':
                    for k, x in enumerate(v):
                        s[f, k] += x
        n, pc = s['n'], lambda x, m: round(100 * x / m, 4)
        nm = name(*c)
        rows.append([nm, n, pc(s['perfect'], n), pc(n - s['perfect'], n), pc(s['newRc'], n), pc(s['newWc'], n), pc(s['beyRc'], n), pc(s['beyWc'], n),
                     pc(s['zright'], s['zbits']), *[pc(s['src', k], s['zright']) for k in (0, 1, 2, 3)],
                     round(s['right1'] / n, 4), round(s['both', 19] / n, 4), pc(s['more'], n), pc(s['same'], n), pc(s['less'], n), s['sec2', 6], s['finboth']])
        course += [[nm, k, LABELS[k] if c[2] == ORDER else '', *[round(s[f, k] / n, 4) for f in ('both', 'one', 'none')], pc(s['two', k], n), pc(s['zany', k], s['zbits'])] for k in range(20)]
        if c[0] == 'free':
            borrowed += [[nm, k + 1, ORDER[k], pc(s['partner', k], n)] for k in range(16)]
        print(nm, 'errors left %.2f%%' % rows[-1][3], flush=True)
    save('conditions', 'condition cases perfect_pct errors_left_pct new_right_pct new_wrong_pct beyond_parts_right_pct beyond_parts_wrong_pct shared_errors_fixed_pct '
         'fixed_asked_there_pct fixed_by_product_pct fixed_at_ab_pct fixed_at_reopening_pct right_at_first_ab right_at_last_ab more_pct same_pct fewer_pct section2_all_swapped section3_both_use_both', rows)
    save('course', 'condition step speaker both_right one_wrong both_wrong answers_differ_pct shared_errors_known_to_one_pct', course)
    save('borrowed', 'condition hand speaker partner_kind_pct', borrowed)


# 2. Every true circuit x every first belief of A x every first belief of B, looking in number order.
def number_order():
    rows = []
    for habit, k in (('same', 0), ('opposite', 1)):
        for ops, after in (('own', 'stay'), ('swap_both', 'stay'), ('own', 'reopen')):
            a = sweep(cond(ops, after, ORDER, 7, k, k, 0), 1)
            rows.append([habit, ops + '/' + after, a.n, round(100 * a.perfect / a.n, 4)])
            print('all cases, number order', *rows[-1], flush=True)
    save('number_order', 'habit condition cases perfect_pct', rows)


# 3. The second engine: kinds of looking orders, a bigger world, changed rules, all speaking orders.
def looks_for(ni, mode, k, seed):
    n, rng, out = 1 << ni, random.Random(seed), []
    for _ in range(k):
        a, b = [], []
        for _ in (0, 1):
            p = list(range(n))
            rng.shuffle(p)
            a += p
            b += {'same': p[:], 'opposite': p[::-1]}[mode] if mode != 'unrelated' else rng.sample(p, n)
        out += a + b
    return (ct.c_uint8 * len(out))(*out)


def per_pair(lib, ni, mode, pairs, n):
    m, rows = len(PAIRED), []
    ints, longs = ct.c_int * m, ct.c_long * m
    for s in range(pairs):
        o, hit, hole = looks_for(ni, mode, 1, s * 10 + {'same': 1, 'unrelated': 2, 'opposite': 3}[mode]), longs(), longs()
        lib.sample(bits(ORDER), m, ints(*[OPS[c[0]] for c in PAIRED]), ints(*[AFTER2[c[1]] for c in PAIRED]), ints(*[c[2] for c in PAIRED]),
                   ct.c_long(n), U(s + 1), o, 1, hit, hole)
        rows.append([100 * x / n for x in hit])
    return rows


HEAD = ' '.join(name(a, b, ORDER, c) for a, b, c in PAIRED)


def report(label, rows):
    swap, back = [r[1] - r[0] for r in rows], [r[3] - r[0] for r in rows]
    print(label, 'swap %+.2f (helped %d/%d) reopen %+.2f (helped %d/%d)' % (mean(swap), sum(x > 0 for x in swap), len(rows), mean(back), sum(x > 0 for x in back), len(rows)), flush=True)


def habits(w4):
    out = []
    for lib, ni, pairs, n in ((w4, 4, 200, 20000), (build('world.c', 'w5', '-DNI=5'), 5, 60, 8000)):
        for mode in ('same', 'unrelated', 'opposite'):
            rows = per_pair(lib, ni, mode, pairs, n)
            report(f'{lib.nworld()} circuits, {mode} looking orders:', rows)
            out += [[lib.nworld(), mode, i, *r] for i, r in enumerate(rows)]
    save('habits', 'circuits looking_orders pair ' + HEAD, out)


def variants():
    out = []
    for label, flags in (('as_designed', []), ('repair_by_fewest_changed_answers', ['-DBY_ANSWERS']), ('ab_takes_a', ['-DTAKE=0']), ('ab_takes_b', ['-DTAKE=1']),
                         ('also_ask_constant_places', ['-DKEEPCONST']), ('ties_to_larger_number', ['-DHIGHTIES'])):
        rows = per_pair(build('world.c', label, '-DNI=4', *flags), 4, 'unrelated', 100, 20000)
        report('rules ' + label + ':', rows)
        out += [[label, i, *r] for i, r in enumerate(rows)]
    save('variants', 'rules pair ' + HEAD, out)


def orders(w4, n=500000):
    o, cols = looks_for(4, 'unrelated', 4000, 99), {}
    for after in ('stay', 'reopen'):
        hit = (ct.c_long * 2400)()
        w4.orders(0, AFTER2[after], 7, ct.c_long(n), U(1234), o, 4000, hit)
        cols[after] = [100 * x / n for x in hit]
    names = [''.join('AB'[w4.order_at(i) >> t & 1] for t in range(16)) for i in range(2400)]
    save('orders', 'order stay reopen', zip(names, cols['stay'], cols['reopen']))
    for after, v in cols.items():
        u = v[names.index(ORDER)]
        print('orders', after, 'range %.2f-%.2f, this order %.2f, rank %d/2400, without reversal %.2f' % (min(v), max(v), u, 1 + sum(x > u for x in v), v[names.index(NO_REVERSAL)]), flush=True)


# 4. The same two questions in the two possible orders. Same evidence, is the head the same?
def two_questions(n=60000):
    dist = (ct.c_uint8 * (480 * 480)).in_dll(engine(), 'D')
    ring = [[sum(1 << j for j in range(480) if dist[g * 480 + j] == d) for d in range(8)] for g in range(480)]

    def ask(g, pool, q, truth):
        pool = keep(pool, q, truth[q])
        if ANSWERS[g][q] != truth[q]:
            x = next(r & pool for r in ring[g] if r & pool)
            g = (x & -x).bit_length() - 1
        return g, pool
    rng, rows = random.Random(99), []
    for before in (0, 6):
        evidence = head = 0
        for _ in range(n):
            truth, g, pool, asked = ANSWERS[rng.randrange(480)], rng.randrange(480), ALL, set()
            for _ in range(before):
                q = rng.choice([x for x in range(32) if x not in asked])
                asked.add(q)
                g, pool = ask(g, pool, q, truth)
            a = rng.choice([x for x in range(16) if x not in asked])
            b = rng.choice([x for x in range(16, 32) if x not in asked])
            g1, p1 = ask(*ask(g, pool, a, truth), b, truth)
            g2, p2 = ask(*ask(g, pool, b, truth), a, truth)
            evidence += p1 != p2
            head += ANSWERS[g1] != ANSWERS[g2]
        rows.append([before, n, evidence, head])
        print('two questions, two orders, after', before, 'earlier questions: evidence differs', evidence, 'head differs %.1f%%' % (100 * head / n), flush=True)
    save('two_questions', 'earlier_questions cases evidence_differs head_differs', rows)


# 5. Full logs of a few runs per condition, for check.py.
def steps(per=40):
    rng, rows = random.Random(31), []
    for c in CONDITIONS:
        for i in range(per):
            look, w, a0, b0 = rng.randrange(len(LOOKS)), *[rng.randrange(480) for _ in range(3)]
            set_looks(look)
            buf, k = (ct.c_int * 180)(), 0
            for t in range(engine().trace(ct.byref(cond(*c)), w, a0, b0, buf)):
                r = buf[t * 9:t * 9 + 9]
                if r[0] < 0:
                    if c[3] >> k & 1:
                        rows.append([name(*c), i, look, w, a0, b0, 'AB', '', '', '', '', *r[6:8]])
                    k += 1
                else:
                    rows.append([name(*c), i, look, w, a0, b0, 'AB'[r[1]], ('look', 'poke')[r[2]], ('differ', 'reopen', 'habit')[r[3]], *r[4:8]])
    save('steps', 'condition run looks true_circuit first_a first_b speaker kind why question answer head_a head_b', rows)
    save('looks', 'id a b', [[i, ' '.join(map(str, a)), ' '.join(map(str, b))] for i, (a, b) in enumerate(LOOKS)])


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    steps()
    two_questions()
    W4 = build('world.c', 'w4', '-DNI=4')
    habits(W4)
    variants()
    orders(W4)
    main_conditions()
    number_order()
