"""An addition to Series and Parallel: reopening only where the two agree by themselves, with no joint answer in the middle.
Python 3.10+ standard library and gcc with OpenMP. Rewrites results/.
    python run.py"""
import csv
import ctypes as ct
import json
import random
import subprocess
import tempfile
from functools import cache
from math import log
from pathlib import Path
from statistics import mean, stdev

HERE = Path(__file__).resolve().parent
OUT = HERE / 'results'
EV, U, STEP = 24, ct.c_uint64, 121                       # one in 121 of all pairs of first beliefs, as in series-and-parallel
ASK, REOPEN, _, _, AB, QUESTION_ONLY = range(6)
WHY = ('differ', 'reopen', 'habit', 'together')
# what happens in the first and in the second half: (joint answer in the middle, the next to speak may reopen)
PLAIN, NATURAL, FORCED_REOPEN, FORCED = (0, 0), (0, 1), (1, 1), (1, 0)
CONDITIONS = {'A': (PLAIN, PLAIN), 'B': (NATURAL, PLAIN), 'C': (PLAIN, NATURAL), 'D': (NATURAL, NATURAL), 'E': (FORCED_REOPEN, FORCED_REOPEN), 'F': (FORCED, FORCED)}


def plan(halves, questions_in_the_middle=True, *, reopen=REOPEN):
    """a run as a list of events (what, who, kind) with a name for each; kind 0 what comes out, 1 can an inner change flip it"""
    own, events, names, hand = {'A': 0, 'B': 1}, [], [], 0
    for s, speakers in enumerate(('ABABAB', 'BABABA', 'ABAB')):
        for i, x in enumerate(speakers):
            hand += 1
            events.append((reopen if s and i == 0 and halves[s - 1][1] else ASK, x, own[x]))
            names.append(f'hand {hand}')
        if s < 2:
            if questions_in_the_middle:
                events.append((ASK, 'AB'[s], s))
                names.append(f'middle {s + 1} question')
            if halves[s][0]:
                events.append((AB, 'AB', 0))
                names.append(f'middle {s + 1} AB')
    return events + [(AB, 'AB', 0)], ['start'] + names + ['last AB']


class Plan(ct.Structure):
    _fields_ = [('n', ct.c_int)] + [(k, ct.c_int * EV) for k in ('what', 'who', 'kind')]


class Acc(ct.Structure):
    _fields_ = [('n', U), ('perfect', U)] + [(k, U * EV) for k in ('both', 'one', 'none', 'differ')] + [('why', (U * 5) * EV)] + \
        [(k, U * EV) for k in ('hit', 'hit2', 'agree', 'fresh', 'opened', 'found')] + [('times', U * 3)]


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
    """the same 400 pairs of looking orders as series-and-parallel: the 100 of mutual-blindness, then 300"""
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


LOOKS = looking_orders()


def set_looks(i):
    a, b = LOOKS[i]
    build().setord((ct.c_int * 96)(*a, *b, *range(32)))          # the third order is for asking together, which is not used here


def cplan(events):
    c = Plan(len(events))
    for i, (what, who, kind) in enumerate(events):
        c.what[i], c.who[i], c.kind[i] = what, int(who == 'B'), kind
    return c


def sweep(c, step=STEP):
    a = Acc()
    build().sweep(ct.byref(c), step, ct.byref(a))
    return {f: getattr(a, f) if t is U else [list(x) for x in getattr(a, f)] if f == 'why' else list(getattr(a, f)) for f, t in Acc._fields_}


def add(x, y):
    return y if x is None else x + y if isinstance(x, int) else [add(p, q) for p, q in zip(x, y)]


def save(name, columns, rows):
    with (OUT / (name + '.csv')).open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns.split())
        w.writerows(rows)


def measure(name, pairs, step=STEP, *, counts=None):
    """errors left (%) for every pair of looking orders, and the sums of everything the engine counts"""
    events, labels = plan(CONDITIONS[name])
    c, left, total = cplan(events), [], None
    for i in pairs:
        set_looks(i)
        a = sweep(c, step)
        left.append(100 * (a['n'] - a['perfect']) / a['n'])
        if counts is not None:
            row = [name, i, a['n'], a['n'] - a['perfect'], *a['times']]
            for hand in ('hand 7', 'hand 13'):
                j = labels.index(hand)
                row.extend([a['agree'][j], a['why'][j][1], a['fresh'][j], a['opened'][j], a['found'][j]])
            counts.append(row)
        total = a if total is None else {k: add(total[k], a[k]) for k in a}
    print(name, f'errors left {mean(left):.3f}%', flush=True)
    return left, total


def se(v):
    return stdev(v) / len(v) ** .5


def tables(left, total):
    save('conditions', 'condition pairs_of_looking_orders cases errors_left_pct standard_error_over_pairs first_100_pairs_pct new_300_pairs_pct both_wrong_at_the_end',
         [[k, len(v), total[k]['n'], round(mean(v), 4), round(se(v), 4), round(mean(v[:100]), 4), round(mean(v[100:]), 4), round(total[k]['none'][len(plan(CONDITIONS[k])[0])] / total[k]['n'], 4)] for k, v in left.items()])
    course, reopening = [], []
    for k, t in total.items():
        names, n = plan(CONDITIONS[k])[1], t['n']
        course += [[k, i, x, *[round(t[f][i] / n, 4) for f in ('both', 'one', 'none')], round(100 * t['differ'][i] / n, 4)] for i, x in enumerate(names)]
        for half, hand in ((1, 'hand 7'), (2, 'hand 13')):
            if CONDITIONS[k][half - 1][1]:
                i = names.index(hand)
                r = t['why'][i][1]
                reopening.append([k, half, hand, round(100 * t['agree'][i] / n, 4), round(100 * r / t['agree'][i], 4), round(100 * r / n, 4), round(t['fresh'][i] / r, 4), round(t['opened'][i] / r, 4),
                                  round((t['fresh'][i] - t['opened'][i]) / r, 4), round(t['fresh'][i] / n, 4), round(100 * t['found'][i] / r, 4)])
    save('course', 'condition step what both_right one_wrong both_wrong answers_differ_pct', course)
    save('reopening', 'condition half hand agree_pct another_fits_pct_of_agreeing reopened_pct new_disagreements_per_reopening of_them_both_had_been_wrong of_them_both_had_been_right '
         'new_disagreements_per_run partner_was_wrong_pct', reopening)
    save('times', 'condition never_pct once_pct twice_pct', [[k, *[round(100 * x / t['n'], 4) for x in t['times']]] for k, t in total.items()])
    save('pairs', 'pair ' + ' '.join(left), [[i, *[round(left[k][i], 5) for k in left]] for i in range(len(LOOKS))])
    effects, d = [], lambda x, y: [p - q for p, q in zip(left[x], left[y])]
    for name, v in [(f'{x} - {y}', d(x, y)) for x, y in ('BA', 'CA', 'DA', 'EA', 'FA', 'DE', 'EF', 'DB', 'DC')] + \
            [('interaction D - B - C + A', [p - q for p, q in zip(d('D', 'B'), d('C', 'A'))]), ('forced agreement x reopening (E - F) - (D - A)', [p - q for p, q in zip(d('E', 'F'), d('D', 'A'))])]:
        effects.append([name, round(mean(v), 4), round(se(v), 4), sum(x < 0 for x in v), sum(x > 0 for x in v), sum(x == 0 for x in v), round(min(v), 4), round(max(v), 4)])
    save('effects', 'difference mean_points standard_error pairs_below_zero pairs_above_zero pairs_equal smallest largest', effects)
    ratios = [('B / A', 'B', 'A'), ('C / A', 'C', 'A'), ('D / A', 'D', 'A'), ('E / F', 'E', 'F'), ('D / E', 'D', 'E'), ('(D x A) / (B x C)', 'DA', 'BC')]
    rows = []
    for name, up, down in ratios:
        value = lambda pick: sum(log(mean(pick(left[k]))) for k in up) - sum(log(mean(pick(left[k]))) for k in down)
        whole, parts = value(lambda v: v), [value(lambda v: v[:i] + v[i + 1:]) for i in range(len(LOOKS))]        # leaving one pair out at a time
        m = mean(parts)
        rows.append([name, round(2.718281828459045 ** whole, 4), round(whole, 4), round(((len(parts) - 1) / len(parts) * sum((p - m) ** 2 for p in parts)) ** .5, 4)])
    save('ratios', 'ratio_of_means value logarithm standard_error_of_logarithm', rows)


def steps(per=200):
    """full logs of a few runs of every condition, for check.py"""
    rng, rows = random.Random(31), []
    for k, halves in CONDITIONS.items():
        events = plan(halves)[0]
        for i in range(per):
            look, w, a0, b0 = rng.randrange(len(LOOKS)), *[rng.randrange(480) for _ in range(3)]
            set_looks(look)
            out = (ct.c_int * (5 * EV))()
            build().trace(ct.byref(cplan(events)), w, a0, b0, out)
            for e, (what, who, _) in enumerate(events):
                why, q, v, a, b = out[5 * e:5 * e + 5]
                rows.append([k, i, look, w, a0, b0, who, *(['', '', '', ''] if what == AB else [('look', 'poke')[q > 15], WHY[why], q, v]), a, b])
    save('steps', 'condition run looks true_circuit first_a first_b speaker kind why question answer head_a head_b', rows)
    save('looks', 'id a b', [[i, *[' '.join(map(str, o)) for o in x]] for i, x in enumerate(LOOKS)])


def totals(step=30011, per=4):
    """everything the engine counts on a small set of cases, for check.py to count again"""
    rows = []
    for i, (k, halves) in enumerate(CONDITIONS.items()):
        for j in range(per):
            look = (i * per + j) * 17 % len(LOOKS)
            set_looks(look)
            rows.append([k, look, step, json.dumps(sweep(cplan(plan(halves)[0]), step))])
    save('totals', 'condition looks step counted', rows)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    steps()
    totals()
    counts = []
    done = {k: measure(k, range(len(LOOKS)), counts=counts) for k in CONDITIONS}
    save('reopening_counts', 'condition pair cases errors never once twice '
         'agree_7 reopened_7 new_7 both_wrong_7 partner_wrong_7 '
         'agree_13 reopened_13 new_13 both_wrong_13 partner_wrong_13', counts)
    tables({k: v[0] for k, v in done.items()}, {k: v[1] for k, v in done.items()})
