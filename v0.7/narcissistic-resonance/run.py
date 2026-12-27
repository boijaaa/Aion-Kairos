"""Narcissistic Resonance(誰よりも優れていたい): 全員が同じ記録を見て、望みだけが違う人たちの計算。結果を results/ に保存する。

    python run.py      2コアで約20分
"""
import csv
import ctypes
import math
import subprocess
import time
from itertools import combinations, product
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED, REPS, PEOPLE = 20261228, 250, (2, 3, 5, 9)
RIGHT, DIFFERENT, TOGETHER = 100, 101, 102
WISHES = {'right': RIGHT, 'above': 0, 'unbeaten': 4, 'different': DIFFERENT, 'together': TOGETHER}   # 0〜4 は同点を勝ちの何分のいくつと数えるか
ASK = {'blind': 0, 'open': 1, 'careful': 2, 'planner': 3}
ROUNDS, MAXN = 33, 9
_engine = None


def circuit(part, bits, flip=0):
    (a, b), (c, d), kinds = part
    gate = lambda kind, x, y: x | y if kind else x & y
    one = gate(kinds[0], bits[a], bits[b]) ^ (flip == 1)
    signals = (*bits, one)
    return gate(kinds[2], one, gate(kinds[1], signals[c], signals[d]) ^ (flip == 2))


def world():
    """480回路の32問の答えを264通りにまとめる。patterns は最初に出てきた順"""
    rows, inputs = [], list(product((0, 1), repeat=4))
    for part in product(combinations(range(4), 2), combinations(range(5), 2), product((0, 1), repeat=3)):
        plain = [circuit(part, x) for x in inputs]
        rows.append(tuple(plain + [int(any(circuit(part, x, k) != y for k in (1, 2))) for x, y in zip(inputs, plain)]))
    patterns = list(dict.fromkeys(rows))
    return patterns, [rows.count(x) for x in patterns], [patterns.index(x) for x in rows]


def build():
    global _engine
    if _engine is None:
        out = HERE / 'engine.so'
        subprocess.run(['gcc', '-std=c11', '-O3', '-march=native', '-Wall', '-Wextra', '-Wpedantic', '-Werror', '-fopenmp', '-fPIC', '-shared', str(HERE / 'engine.c'), '-lm', '-o', str(out)], check=True)
        library = ctypes.CDLL(str(out))
        out.unlink()
        patterns, weight, pattern_of = world()
        if max(weight) * 4 > 255:
            raise ValueError('重みが8ビットに入らない')
        distance = [sum(x != y for x, y in zip(a, b)) for a in patterns for b in patterns]
        bits = [sum(value << q for q, value in enumerate(row)) for row in patterns]
        library.world = (len(patterns), (ctypes.c_uint8 * len(distance))(*distance), (ctypes.c_uint8 * len(weight))(*weight), (ctypes.c_uint32 * len(bits))(*bits), (ctypes.c_int32 * 480)(*pattern_of))
        _engine = library
    return _engine


def ints(values):
    return (ctypes.c_int32 * len(values))(*values)


def simulate(wishes, silent, ask, people=1, last=0, seed=SEED, reps=REPS):
    engine = build()
    out = (ctypes.c_int64 * engine.sums_size())()
    engine.simulate(*engine.world, len(wishes), ints(wishes), ints(silent), ASK[ask], people, last, ctypes.c_uint64(seed), reps, out)
    return unpack(list(out))


def unpack(flat):
    take = iter(flat)
    line = lambda n=ROUNDS: [next(take) for _ in range(n)]
    z = {name: line() for name in ('asked', 'open', 'agree', 'anyone', 'left', 'split', 'best')}
    z.update({name: [line(MAXN) for _ in range(ROUNDS)] for name in ('top', 'beaten', 'error', 'nearest')})
    z['square'] = [line(3) for _ in range(2)]
    return z


def trace(wishes, silent, ask, people, last, seed, trial):
    engine = build()
    steps = (ctypes.c_int32 * (ROUNDS * (MAXN + 1)))(*[-1] * (ROUNDS * (MAXN + 1)))
    engine.trace(*engine.world, len(wishes), ints(wishes), ints(silent), ASK[ask], people, last, ctypes.c_uint64(seed), trial, steps)
    return list(steps)


def settle(wishes, record, passes=40, seed=SEED, reps=10):
    engine = build()
    out = (ctypes.c_int64 * 6)()
    engine.settle(*engine.world, len(wishes), ints(wishes), record, passes, ctypes.c_uint64(seed), reps, out)
    return list(out)


def conditions():
    """(part, 名前, 望みの並び, 黙っている人, 割れないときの聞き方, 人の答えを使うか)。先頭の人が B と C の above"""
    for n in PEOPLE:
        for name, wish in WISHES.items():
            for ask in ('blind', 'open', 'careful'):
                yield 'A same wish', name, [wish] * n, [0] * n, ask, 1
    for n in PEOPLE:
        for others in ('right', 'unbeaten'):
            for silent in (0, 1):
                for ask in ('blind', 'open', 'careful'):
                    yield 'B one above', f'above + {others}', [0] + [WISHES[others]] * (n - 1), [silent] + [0] * (n - 1), ask, 1
    for k in range(6):
        for others in ('right', 'unbeaten'):
            yield 'C some above', f'{k} above + {others}', [0] * k + [WISHES[others]] * (5 - k), [0] * 5, 'open', 1
    for n in PEOPLE:
        for tie in range(5):
            yield 'D worth of a tie', f'{tie}/4', [tie] * n, [0] * n, 'open', 1
    for ask in ('planner', 'open', 'blind'):
        yield 'reference', f'question chosen without anyone: {ask}', [RIGHT] * 2, [0] * 2, ask, 0


def followups():
    """最初の結果を見てから足した条件(design2.md)。people=2 は、いちばん半々に割れている問いを聞く。最後の1は、先頭の人がいつも最後に選ぶ"""
    for n in PEOPLE:
        for others in ('right', 'unbeaten'):
            yield 'F one above, choosing last', f'above + {others}', [0] + [WISHES[others]] * (n - 1), [0] * n, 'open', 1, 1
    for n in PEOPLE:
        for name, wish in WISHES.items():
            yield 'G most even split', name, [wish] * n, [0] * n, 'open', 2, 0
    for k in range(6):
        yield 'G most even split', f'{k} above + right', [0] * k + [RIGHT] * (5 - k), [0] * 5, 'open', 2, 0


def at_rest(wish):
    """記録がないとき、誰も答えを変えたくならない組み合わせを全部数える。戻り値は2人の組、3人の組(同じ答えを持つ場合も含む)"""
    engine = build()
    p, distance, weight = engine.world[:3]
    out = (ctypes.c_uint8 * p ** 3)()
    engine.replies(p, distance, weight, wish, out)
    flat = bytes(out)
    best = lambda a, b: flat[(a * p + b) * p:(a * p + b + 1) * p]
    pairs = [(a, b) for a in range(p) for b in range(a, p) if best(b, b)[a] and best(a, a)[b]]
    triples = [(a, b, c) for a in range(p) for b in range(a, p) for c in range(b, p) if best(a, b)[c] and best(a, c)[b] and best(b, c)[a]]
    return pairs, triples


def ratio(z, k, tops):
    """決まるまでの回のうち、優れていた回の割合と標準誤差(1試行を1つの単位とする)"""
    trials, rounds = sum(z['asked']), sum(z['open'])
    share = tops / rounds
    a, b, c = z['square'][k]
    return 100 * share, 100 * math.sqrt(max(0, a - 2 * share * c + share * share * b)) / rounds, tops / trials


GROUP = ('part group people silent when_not_split trials questions questions_se all_alike_pct split_places anyone_top_pct anyone_top_se first_top_pct first_top_se first_beaten_pct '
         'first_top_rounds first_error others_error everyone_error best_error first_to_nearest everyone_to_nearest').split()


def group_row(z, part, name, wishes, silent, ask, people, last=0):
    n, trials, rounds = len(wishes), sum(z['asked']), sum(z['open'])
    mean = sum(q * c for q, c in enumerate(z['asked'])) / trials
    spread = sum((q - mean) ** 2 * c for q, c in enumerate(z['asked'])) / (trials - 1)
    person = lambda name, who: sum(row[i] for row in z[name] for i in who) / len(who) / rounds
    everyone, others = range(n), range(1, n)
    anyone, first = ratio(z, 1, sum(z['anyone'])), ratio(z, 0, sum(row[0] for row in z['top']))
    return [part, name, n if people else '', 'yes' if any(silent) else 'no', ask, trials, round(mean, 4), round(math.sqrt(spread / trials), 4)] + ([''] * 14 if not people else
           [round(x, 4) for x in (100 * sum(z['agree']) / rounds, sum(z['split']) / rounds, *anyone[:2], *first[:2], 100 * person('beaten', [0]), first[2], person('error', [0]), person('error', others),
                                  person('error', everyone), sum(z['best']) / rounds, person('nearest', [0]), person('nearest', everyone))])


ROUND = 'part group people silent when_not_split questions_so_far still_open_pct patterns_left all_alike_pct anyone_top_pct first_top_pct first_beaten_pct first_error others_error best_error first_to_nearest'.split()


def round_rows(z, part, name, wishes, silent, ask, people, last=0):
    n, trials = len(wishes), sum(z['asked'])
    for t, rounds in enumerate(z['open']):
        if rounds:
            person = lambda name, who: sum(z[name][t][i] for i in who) / len(who) / rounds
            yield [part, name, n if people else '', 'yes' if any(silent) else 'no', ask, t, round(100 * rounds / trials, 4), round(z['left'][t] / rounds, 4)] + ([''] * 8 if not people else
                  [round(x, 4) for x in (100 * z['agree'][t] / rounds, 100 * z['anyone'][t] / rounds, 100 * person('top', [0]), 100 * person('beaten', [0]), person('error', [0]), person('error', range(1, n)), z['best'][t] / rounds, person('nearest', [0]))])


def save(name, header, rows):
    (HERE / 'results').mkdir(exist_ok=True)
    with (HERE / 'results' / name).open('w', encoding='utf-8', newline='') as f:
        out = csv.writer(f, lineterminator='\n')
        out.writerow(header)
        out.writerows(rows)


def follow_up():
    save('followup.csv', GROUP, [group_row(simulate(*c[2:]), *c) for c in followups()])
    rows = []
    for name in ('above', 'unbeaten'):
        rows += [[name, people, len(found)] for people, found in zip((2, 3), at_rest(WISHES[name]))]
    save('at_rest.csv', ['wish', 'people', 'combinations_at_rest_with_no_record'], rows)


def main():
    began, groups, rounds, asked = time.time(), [], [], []
    for c in conditions():
        z = simulate(*c[2:])
        groups.append(group_row(z, *c))
        rounds += round_rows(z, *c)
        asked += [[*groups[-1][:5], q, count] for q, count in enumerate(z['asked']) if count]
    save('groups.csv', GROUP, groups)
    save('by_round.csv', ROUND, rounds)
    save('questions.csv', 'part group people silent when_not_split questions trials'.split(), asked)
    settled = []
    for name, wish in WISHES.items():
        for n in PEOPLE:
            for record in (0, 2, 4, 6):
                a, b, passes, alike, near, changes = settle([wish] * n, record)
                settled.append([name, n, record, a, b, round(100 * b / a, 4), round(100 * math.sqrt(b / a * (1 - b / a) / a), 4), round(passes / b, 4) if b else '', round(100 * alike / a, 4), round(near / a / n, 4), round(changes / (a - b), 4) if a > b else ''])
    save('settle.csv', 'wish people questions_before trials settled settled_pct settled_se passes_when_settled settled_all_alike_pct to_nearest_at_the_end changes_in_last_pass_when_not_settled'.split(), settled)
    follow_up()
    print(len(groups), 'groups,', round(time.time() - began), 's')


if __name__ == '__main__':
    main()
