"""Contest for the right to observe. Python 3.10+ standard library and gcc with OpenMP. Rewrites results/ (about two minutes).
    python run.py"""
import csv
import ctypes as ct
import random
import subprocess
import tempfile
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / 'results'
G = ct.c_long
ORDER = 'ABABABBABABAABAB'
CODE = sum((x == 'B') << i for i, x in enumerate(ORDER))
RACES = ['fewest_changes', 'most_alternatives', 'coin', 'last_speaker', 'other_person']
SEEN = ['public', 'private']


class Cfg(ct.Structure):
    _fields_ = [(k, ct.c_int) for k in 'rule priv race emerge anykind forced'.split()]


class Acc(ct.Structure):
    _fields_ = [('n', G), ('left', G), ('same', (G * 3) * 2), ('openB', G * 2), ('alt', G * 3), ('alt_all', G), ('out', (G * 4) * 16),
                ('right6', ((G * 2) * 7) * 2), ('len', (G * 17) * 3), ('nab', G * 8)]


@cache
def build():
    with tempfile.TemporaryDirectory() as directory:
        lib = Path(directory) / 'engine.so'
        subprocess.run(['gcc', '-O3', '-march=native', '-fopenmp', '-shared', '-fPIC', '-o', str(lib), str(HERE / 'engine.c')], check=True)
        lib = ct.CDLL(str(lib))
    lib.init()
    lib.accsize.restype = ct.c_size_t
    if lib.accsize() != ct.sizeof(Acc):
        raise RuntimeError('Unexpected C structure size')
    return lib


def looking_orders(k, seed=7):
    r, o = random.Random(seed), []
    for _ in range(k * 4):
        o += r.sample(range(16), 16)
    return (ct.c_uint8 * len(o))(*o)


NL = 5000
LOOKS = looking_orders(NL)


def contest(n=2_000_000, **k):
    a, h = Acc(), (G * 65536)()
    build().contest(ct.byref(Cfg(**(dict(rule=0, priv=0, race=0, emerge=0, anykind=0, forced=-1) | k))), G(n), ct.c_uint64(3), LOOKS, NL, ct.byref(a), h)
    return a, h


def pc(x, n):
    return round(100 * x / n, 4)


def passes(rule):
    return '+'.join(x for i, x in enumerate(('win', 'loss', 'both_right', 'both_wrong')) if rule >> i & 1) or 'never'


def rank(h):
    return 1 + sum(x > h[CODE] for x in h)


def save(name, columns, rows):
    with (OUT / (name + '.csv')).open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns.split())
        w.writerows(rows)


def rules():
    rows = []
    for p in (0, 1):
        for r in range(16):
            a, h = contest(rule=r, priv=p)
            s = [pc(x, a.n) for ab in a.same for x in ab]
            rows.append([SEEN[p], r, passes(r), a.n, pc(a.left, a.n), *[pc(x, a.n) for x in a.alt], pc(a.alt_all, a.n), h[CODE], rank(h), *s, *[pc(x, a.n) for x in a.openB]])
            print(*rows[-1], flush=True)
    save('rules', 'answers rule passes_on cases errors_left_pct alternating1_pct alternating2_pct alternating3_pct alternating_all_pct this_order_count this_order_rank '
         'ab1_same_pct ab1_other_pct ab1_tie_pct ab2_same_pct ab2_other_pct ab2_tie_pct b_opens1_pct b_opens2_pct', rows)


def openers():
    rows = []
    for k in (0, 1):
        for race, name in enumerate(RACES):
            for r in (14, 15):
                a, h = contest(rule=r, race=race, anykind=k)
                rows.append([('own', 'both')[k], name, r, a.n, pc(a.left, a.n), *[pc(x, a.n) for ab in a.same for x in ab], h[CODE], rank(h)])
    save('openers', 'kinds decided_by rule cases errors_left_pct ab1_same_pct ab1_other_pct ab1_tie_pct ab2_same_pct ab2_other_pct ab2_tie_pct this_order_count this_order_rank', rows)


def holding():
    rows = []
    for p in (0, 1):
        s = [[[0, 0] for _ in range(7)] for _ in (0, 1)]
        for m in range(64):
            a, _ = contest(n=60000, priv=p, forced=m | (CODE & ~63))
            for z in (0, 1):
                for k in range(7):
                    for i in (0, 1):
                        s[z][k][i] += a.right6[z][k][i]
        r = [[x / n for x, n in q] for q in s]
        rows += [[SEEN[p], k, round(r[0][k], 4), round(r[1][k], 4), round(((r[0][k] - r[1][6 - k]) + (r[1][k] - r[0][6 - k])) / 2, 4)] for k in range(7)]
    save('holding', 'answers hands_held a_right_of_32 b_right_of_32 own_minus_partner', rows)


def sections():
    rows = []
    for p in (0, 1):
        for r in (2, 6, 10, 14, 15):
            a, _ = contest(rule=r, priv=p, emerge=1)
            rows += [[SEEN[p], r, passes(r), s + 1, sum(a.len[s]), *[pc(x, sum(a.len[s])) for x in list(a.len[s])[1:]]] for s in range(3)]
    save('sections', 'answers rule passes_on section cases ' + ' '.join(f'hands{i}' for i in range(1, 17)), rows)


def steps(per=4):
    rng, rows, used = random.Random(5), [], {}
    for c in [(r, p, c, e, k) for r in range(16) for p in (0, 1) for c in (0, 1) for e in (0, 1) for k in (0, 1)]:
        for i in range(per):
            w, a, b, coins, look = *[rng.randrange(480) for _ in range(3)], rng.getrandbits(40), rng.randrange(40)
            used[look] = list(LOOKS[look * 64:look * 64 + 64])
            buf = (ct.c_int * 512)()
            n = build().trace(ct.byref(Cfg(*c, -1)), w, a, b, (ct.c_uint8 * 64)(*used[look]), ct.c_uint64(coins), buf)
            rows += [['-'.join(map(str, c)), i, look, coins, w, a, b, ('ask', 'ab', 'open')[buf[t * 8]], *buf[t * 8 + 1:t * 8 + 7]] for t in range(n)]
    save('steps', 'rule_private_race_emerge_bothkinds run looks coins true_circuit first_a first_b event who x y z head_a head_b', rows)
    save('looks', 'id order', [[k, ' '.join(map(str, v))] for k, v in sorted(used.items())])


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    steps()
    rules()
    openers()
    holding()
    sections()
