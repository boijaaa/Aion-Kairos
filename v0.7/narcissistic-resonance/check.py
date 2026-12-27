"""engine.c と run.py の計算を、別の書き方でやり直す。

1本ずつ距離を足す代わりに、480回路の集合を480ビットの整数で持つ。FAR[x][k] は、答え x との違いが k より大きい回路の集合。
「自分の誤りがほかの全員より少ない」のは、ある k で「自分は k 以下、ほかは全員 k より大きい」とき、という形で数える。

    python check.py             約30秒
    python check.py --long      別の乱数の試行を600回に増やす。約2分
"""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run  # noqa: E402

ALL, WORD = (1 << 480) - 1, (1 << 64) - 1

# ------------------------------------------------------------ 回路。番号から直接、AND を掛け算、OR を 1-(1-x)(1-y) で計算する
INPUT_4 = [(a, b) for a in range(4) for b in range(a + 1, 4)]
INPUT_5 = [(a, b) for a in range(5) for b in range(a + 1, 5)]


def answers(number):
    (a, b), (c, d) = INPUT_4[number // 80], INPUT_5[number // 8 % 10]
    gate = lambda bit, x, y: 1 - (1 - x) * (1 - y) if number & bit else x * y
    out = []
    for x in range(16):
        wire = [x >> k & 1 for k in (3, 2, 1, 0)]
        one = gate(4, wire[a], wire[b])
        last = lambda first, turn: gate(1, first, abs(turn - gate(2, *((wire + [first])[k] for k in (c, d)))))
        out.append((last(one, 0), int(last(1 - one, 0) != last(one, 0) or last(one, 1) != last(one, 0))))
    return [y for y, _ in out] + [z for _, z in out]


ROWS = [answers(j) for j in range(480)]
KIND = {}
for j, row in enumerate(ROWS):
    KIND.setdefault(tuple(row), []).append(j)
PATTERNS, CIRCUITS = list(KIND), list(KIND.values())                                       # 264通りと、それぞれの回路番号
OF = {j: x for x, group in enumerate(CIRCUITS) for j in group}
SAME = [sum(1 << j for j in group) for group in CIRCUITS]
ONE = [sum(1 << j for j in range(480) if ROWS[j][q]) for q in range(32)]                    # 問い q に1と答える回路
GAP = [[sum(a != b for a, b in zip(x, y)) for y in PATTERNS] for x in PATTERNS]
FAR = [[sum(SAME[y] for y in range(264) if GAP[x][y] > k) for k in range(max(map(max, GAP)))] for x in range(264)]
LEVELS = range(len(FAR[0]))


class Engine_numbers:
    """engine.c と同じ乱数の列"""

    def __init__(self, seed, trial):
        self.s = self.mix((self.mix(seed) + trial) & WORD)

    @staticmethod
    def mix(z):
        z = (z ^ z >> 30) * 0xBF58476D1CE4E5B9 & WORD
        z = (z ^ z >> 27) * 0x94D049BB133111EB & WORD
        return z ^ z >> 31

    def below(self, m):
        self.s = self.s + 0x9E3779B97F4A7C15 & WORD
        return int((self.mix(self.s) >> 11) / 2 ** 53 * m)


class Own_numbers:
    def __init__(self, seed):
        self.r = random.Random(seed)

    def below(self, m):
        return self.r.randrange(m)


def pick(candidates, r):
    """答えの組 candidates の中の回路を1本、同じ確率で選ぶ"""
    circuits = [x for x in candidates for _ in CIRCUITS[x]]
    return circuits[r.below(len(circuits))]


def values(alive, wish, others):
    left = [x for x in range(264) if alive & SAME[x]]
    beyond = []                                                                            # beyond[k]: ほかの全員の誤りが k より大きくなる正解の集合
    for k in LEVELS:
        both = alive
        for h in others:
            both &= FAR[h][k]
        beyond.append(both)
    value = {}
    for x in left:
        if wish == run.RIGHT:
            value[x] = -sum((alive & FAR[x][k]).bit_count() for k in LEVELS)
        elif wish == run.TOGETHER:
            value[x] = -sum((beyond[k] & FAR[x][k]).bit_count() for k in LEVELS) if others else -sum((alive & FAR[x][k]).bit_count() for k in LEVELS)
        elif wish == run.DIFFERENT:
            value[x] = min((GAP[x][h] for h in others), default=0)
        else:
            above = below = 0
            for k in LEVELS:
                above |= beyond[k] & ~FAR[x][k]
                below |= alive & ~beyond[k] & FAR[x][k]
            if not others:
                above, below = alive, 0
            tie = alive & ~above & ~below
            value[x] = 4 * above.bit_count() + wish * tie.bit_count()
    return value


def choose(alive, wish, mine, others, r):
    value = values(alive, wish, others)
    top = max(value.values())
    return mine if value[mine] == top else pick([x for x in value if value[x] == top], r)


def table(name):
    with (HERE / 'results' / name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def shuffled(n, r):
    order = list(range(n))
    for i in range(n - 1, 0, -1):
        j = r.below(i + 1)
        order[i], order[j] = order[j], order[i]
    return order


def ask(alive, shown, asked, how, people, r):
    split = [q for q in range(32) if len({PATTERNS[h][q] for h in shown}) > 1] if people else []
    if split and people == 2:
        uneven = {q: abs(2 * sum(PATTERNS[h][q] for h in shown) - len(shown)) for q in split}
        split = [q for q in split if uneven[q] == min(uneven.values())]
    if split:
        places = split
    elif how == 'blind':
        places = [q for q in range(32) if q not in asked]
    else:
        ones, total = [(alive & ONE[q]).bit_count() for q in range(32)], alive.bit_count()
        places = [q for q in range(32) if 0 < ones[q] < total]
        if how != 'open':
            score = {q: min(ones[q], total - ones[q]) if how == 'planner' else total - ones[q] if PATTERNS[shown[-1]][q] else ones[q] for q in places}
            places = [q for q in places if score[q] == max(score.values())]
    return places[r.below(len(places))]


def hear(alive, q, truth, held, r):
    alive &= ONE[q] if PATTERNS[truth][q] else ALL & ~ONE[q]
    left = [x for x in range(264) if alive & SAME[x]]
    return alive, [h if alive & SAME[h] else pick(left, r) for h in held], len(left)


def play(wishes, silent, how, people, last, truth, r):
    """1試行。各回の (選び直したあとの答え, 質問, 残っている答えの組の数) を返す"""
    n, alive, asked, left, story = len(wishes), ALL, [], 264, []
    held = [OF[r.below(480)] for _ in range(n)]
    while left > 1:
        order = shuffled(n, r)
        for i in sorted(order, key=lambda i: i == 0) if last else order:
            held[i] = choose(alive, wishes[i], held[i], [held[j] for j in range(n) if j != i and not silent[j]], r)
        q = ask(alive, [h for h, quiet in zip(held, silent) if not quiet], asked, how, people, r)
        story.append((list(held), q, left))
        asked.append(q)
        alive, held, left = hear(alive, q, truth, held, r)
    return story


def add(z, story, truth, silent):
    """run.unpack と同じ形の合計に、1試行を足す"""
    tops = [0, 0]
    for t, (held, q, left) in enumerate(story):
        error = [GAP[h][truth] for h in held]
        first = [e < min(error[:i] + error[i + 1:]) for i, e in enumerate(error)]
        shown = [PATTERNS[h] for h, quiet in zip(held, silent) if not quiet]
        split = sum(len(set(column)) > 1 for column in zip(*shown))
        for name, x in (('open', 1), ('agree', split == 0), ('anyone', any(first)), ('left', left), ('split', split), ('best', min(error))):
            z[name][t] += x
        for i, h in enumerate(held):
            for name, x in (('top', first[i]), ('beaten', error[i] > min(error)), ('error', error[i]), ('nearest', min([32] + [GAP[h][g] for j, g in enumerate(held) if j != i]))):
                z[name][t][i] += x
        tops[0] += first[0]
        tops[1] += any(first)
    z['asked'][len(story)] += 1
    for k in (0, 1):
        for i, x in enumerate((tops[k] ** 2, len(story) ** 2, tops[k] * len(story))):
            z['square'][k][i] += x


def empty():
    return run.unpack([0] * run.build().sums_size())


def stories_from_engine(wishes, silent, how, people, last, seed, trial):
    steps, n, story, alive, truth = run.trace(wishes, silent, how, people, last, seed, trial), len(wishes), [], ALL, OF[trial % 480]
    while alive & ~SAME[truth]:
        held, q = steps[:n], steps[n]
        steps = steps[n + 1:]
        story.append((held, q, sum(1 for s in SAME if alive & s)))
        alive &= ONE[q] if PATTERNS[truth][q] else ALL & ~ONE[q]
    assert set(steps) <= {-1}
    return story


def main():
    patterns, weight, pattern_of = run.world()
    assert [tuple(x) for x in patterns] == PATTERNS and weight == [len(c) for c in CIRCUITS] and pattern_of == [OF[j] for j in range(480)]
    conditions = [(*x, 0) for x in run.conditions()] + list(run.followups())

    looks = 0
    for k, (part, name, wishes, silent, how, people, last) in enumerate(conditions):
        for trial in range(37 * k, 37 * k + (4 if len(wishes) < 9 else 2)):
            mine = play(wishes, silent, how, people, last, OF[trial % 480], Engine_numbers(run.SEED, trial))
            assert mine == stories_from_engine(wishes, silent, how, people, last, run.SEED, trial), (name, trial)
            looks += len(mine)
    print(f'{len(conditions)} conditions, {looks} rounds played again: every answer held and every question identical')

    for wishes, silent, how in (([0] * 3, [0] * 3, 'open'), ([0, run.RIGHT, run.RIGHT], [1, 0, 0], 'blind'), ([4, 100, 0, 101, 102], [0] * 5, 'careful')):
        z = empty()
        for trial in range(480):
            add(z, stories_from_engine(wishes, silent, how, 1, 0, 5, trial), OF[trial % 480], silent)
        assert z == run.simulate(wishes, silent, how, seed=5, reps=1)
    print('sums over 3 x 480 trials identical')

    for wish, n, record in ((0, 2, 4), (0, 3, 4), (4, 3, 2), (101, 3, 4)):
        out = [0] * 6
        for trial in range(480):
            r, alive, left, truth = Engine_numbers(5, trial), ALL, 264, OF[trial]
            held = [OF[r.below(480)] for _ in range(n)]
            for _ in range(record):
                if left > 1:
                    alive, held, left = hear(alive, ask(alive, [], [], 'open', 0, r), truth, held, r)
            changed, passes = 1, 0
            while left > 1 and changed and passes < 12:
                before, passes, changed = list(held), passes + 1, 0
                for i in shuffled(n, r):
                    new = choose(alive, wish, held[i], held[:i] + held[i + 1:], r)
                    changed += new != held[i]
                    held[i] = new
            if left > 1:
                near = sum(min(GAP[h][g] for j, g in enumerate(held) if j != i) for i, h in enumerate(held))
                out = [a + b for a, b in zip(out, (1, not changed, 0 if changed else passes, not changed and len(set(held)) == 1, near, changed))]
        assert out == run.settle([wish] * n, record, passes=12, seed=5, reps=1), (wish, n, record)
    print('settling identical')

    # 「差をつけたい」は「正しくありたい」と同じ: ほかの人の答えが何でも、差の平均は自分の誤りの平均と定数しか違わない
    r = random.Random(1)
    for _ in range(300):
        alive = ALL
        for q in r.sample(range(32), r.randrange(6)):
            alive = alive & ONE[q] or alive
        others = [r.randrange(264) for _ in range(r.choice((1, 2, 4)))]
        left, truths = [x for x in range(264) if alive & SAME[x]], [j for j in range(480) if alive >> j & 1]
        gain = [sum(min(GAP[h][OF[j]] for h in others) - GAP[x][OF[j]] for j in truths) + sum(GAP[x][OF[j]] for j in truths) for x in left[:12]]
        assert len(set(gain)) == 1
    print('wishing for a large margin is wishing to be right: 300 random situations')

    # 記録がないときの、いちばん良い返し方と、誰も変えたくならない組み合わせ
    for wish, name in ((0, 'above'), (4, 'unbeaten')):
        pairs, triples = run.at_rest(wish)

        def reply(*others):
            value = values(ALL, wish, others)
            top = max(value.values())
            return {x for x in value if value[x] == top}
        alone = [reply(h) for h in range(264)]
        assert pairs == [(a, b) for a in range(264) for b in range(a, 264) if a in alone[b] and b in alone[a]]
        for a, b, c in r.sample(triples, min(20, len(triples))):
            assert a in reply(b, c) and b in reply(a, c) and c in reply(a, b)
        rest, seen = set(triples), 0
        while seen < 60:                                                                   # 無作為な2人の答えに、いちばん良い返しを足した3人は、下の表にあるときだけ落ち着いている
            a, b = r.randrange(264), r.randrange(264)
            c = min(reply(a, b))
            assert (tuple(sorted((a, b, c))) in rest) == (a in reply(b, c) and b in reply(a, c))
            seen += 1
        saved = {x['people']: int(x['combinations_at_rest_with_no_record']) for x in table('at_rest.csv') if x['wish'] == name}
        assert saved == {'2': len(pairs), '3': len(triples)}
    print('replies with no record: every pair, 60 random triples and the saved counts agree')

    saved = {(x['part'], x['group'], x['people'], x['silent'], x['when_not_split']): x for x in table('groups.csv') + table('followup.csv')}
    assert len(saved) == len(conditions)
    worst, trials = 0, 600 if '--long' in sys.argv else 80
    for part, name, wishes, silent, how, people, last in conditions:
        if part[0] in 'ABF' and len(wishes) == 3 and how == 'open' or part[0] == 'G' and len(wishes) == 5 and name in ('above', '1 above + right') or part == 'reference':
            z, own = empty(), Own_numbers(f'{part} {name} {silent}')
            for _ in range(trials):
                truth = OF[own.below(480)]
                add(z, play(wishes, silent, how, people, last, truth, own), truth, silent)
            row = dict(zip(run.GROUP, run.group_row(z, part, name, wishes, silent, how, people)))
            old = saved[part, name, str(row['people']), row['silent'], how]
            for value, error in (('questions', 'questions_se'), ('anyone_top_pct', 'anyone_top_se'), ('first_top_pct', 'first_top_se')):
                if row[value] != '' and row[error]:
                    worst = max(worst, abs(row[value] - float(old[value])) / math.hypot(row[error], float(old[error])))
    print(f'{trials} trials of its own per condition, with other random numbers: the largest difference from the saved tables is {worst:.2f} standard errors')
    assert worst < 4.5


if __name__ == '__main__':
    main()
