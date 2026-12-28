"""Replay results/runs.csv and results/steps.csv step by step, count results/recount.csv again, and work out results/best.csv and results/effects.csv again.
Plain Python 3.10+. Uses neither gcc nor engine.c nor run.py. Where the engine renames circuits, this renames the facts that were heard, one by one."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
from collections import Counter, defaultdict
from itertools import combinations, groupby, permutations
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / 'natural-agreement' / 'results'
PAIR1, PAIR2 = list(combinations(range(4), 2)), list(combinations(range(5), 2))
PARTS = [(frozenset(PAIR1[j // 80]), frozenset(PAIR2[j // 8 % 10]), (j >> 2 & 1, j >> 1 & 1, j & 1)) for j in range(480)]
NUMBER = {p: j for j, p in enumerate(PARTS)}
LANG = [(p, f) for p in permutations(range(4)) for f in (0, 1)]                 # what my wire i is called by the other, and whether 0 and 1 are swapped
MIDDLE, REOPEN = {'nothing': 0, 'names': 1, 'joint answer': 2}, {'never': 0, 'if agreed': 1, 'always': 2, 'reopen': 2}
OPTIONS = {'different names': {}, 'same names known': dict(known=True, different=False), 'same names not known': dict(different=False), 'together twice': dict(together=(0, 1)),
           'together first only': dict(together=(0,)), 'together second only': dict(together=(1,)), 'together twice at chosen places': dict(together=(0, 1), choose=True),
           '30 questions': dict(hands=(10, 10, 8)), 'all 32 questions': dict(hands=(10, 10, 10)), 'renaming is free': dict(price=0), 'renaming costs 3': dict(price=3),
           'first dictionaries at random': dict(start=True), 'ties to larger numbers': dict(ties=True)}


def output(j, z, flip):
    one, two, (k1, k2, k3) = PARTS[j]
    gate = lambda kind, values: any(values) if kind else all(values)
    z = list(z) + [gate(k1, [z[i] for i in one]) != (flip == 1)]
    return int(gate(k3, [z[4], gate(k2, [z[i] for i in two]) != (flip == 2)]))


BITS = [tuple(b == '1' for b in format(x, '04b')) for x in range(16)]
ANS = [[output(j, b, 0) for b in BITS] + [int(output(j, b, 0) != output(j, b, 1) or output(j, b, 0) != output(j, b, 2)) for b in BITS] for j in range(480)]
CONSTANT = {q for q in range(32) if len({a[q] for a in ANS}) == 1}
EDITS = [[len(a[0] - b[0]) + len(a[1] - b[1]) + sum(x != y for x, y in zip(a[2], b[2])) for b in PARTS] for a in PARTS]


def turn(q, v, lang):
    """a question and its answer, said again in the other person's names"""
    p, f = lang
    new = [0] * 4
    for i in range(4):
        new[p[i]] = int(BITS[q % 16][i]) ^ f
    x = int(''.join(map(str, new)), 2)
    return (x, v ^ f) if q < 16 else (16 + x, v)


TURN = [[[turn(q, v, l) for v in (0, 1)] for q in range(32)] for l in LANG]
BACK = [next(k for k in range(48) if all(TURN[k][TURN[l][q][v][0]][TURN[l][q][v][1]] == (q, v) for q in range(32) for v in (0, 1))) for l in range(48)]
FAR = [[sum(x != y for x, y in zip(a[0], b[0])) + (a[1] != b[1]) for b in LANG] for a in LANG]


def said(answers, lang):
    """a whole sheet of 32 answers in the other person's names"""
    out = [None] * 32
    for q, v in enumerate(answers):
        x, y = TURN[lang][q][v]
        out[x] = y
    return out


def rename(j, lang):
    """the same circuit in the other person's names, by moving its wires"""
    p, f = LANG[lang]
    one, two, kinds = PARTS[j]
    return NUMBER[frozenset(p[i] for i in one), frozenset(i if i == 4 else p[i] for i in two), tuple(k ^ f for k in kinds)]


RENAME = [[rename(j, l) for j in range(480)] for l in range(48)]


def play(way, looks, w, a0, b0, sigma=0, ga=0, gb=0, known=False, different=True, price=1, ties=False, hands=(6, 6, 4), together=(), choose=False, start=False):
    """one run: the log, whether something is wrong at the end, and for hands 7 and 13 (agreed, although the names were off)"""
    middle, reopen = (table[k] for table, k in zip((MIDDLE, REOPEN), way.split(' / ')))
    truth, head, words = [ANS[w], said(ANS[w], sigma)], [a0, b0], [ga, gb]
    heard, seen, log, agreed = [[], []], [], [], []                               # what each asked, in own names; places both looked at (name for A, name for B)
    langs, size = [0] if known else list(range(48)), lambda h, g: (479 - h, 47 - g) if ties else (h, g)

    def possible(x, g):                                                         # can g turn the other's names into those of x?
        return all(TURN[g][s[1 - x]][0][0] == s[x] for s in seen)

    def fits(x, h, g):
        return possible(x, g) and all(ANS[h][q] == v for q, v in heard[x]) and all(ANS[h][TURN[g][q][v][0]] == TURN[g][q][v][1] for q, v in heard[1 - x])

    def nearest(x, choices, ask=None):
        best, own = None, [h for h in range(480) if all(ANS[h][q] == v for q, v in heard[x])]
        for g in choices:
            if possible(x, g):
                other, d = [TURN[g][q][v] for q, v in heard[1 - x]], FAR[words[x]][g]
                for h in own:
                    if all(ANS[h][q] == v for q, v in other) and (ask is None or any(ANS[h][q] != ANS[head[x]][q] for q in ask)):
                        key = (EDITS[head[x]][h] + price * d, d) + size(h, g)
                        if best is None or key < best[0]:
                            best = key, h, g
        return best and best[1:]

    def one_for_both():
        a, b = head
        if words[0] == BACK[words[1]] and ANS[a] == said(ANS[b], words[0]):
            return min((a, RENAME[words[0]][b]), key=lambda h: size(h, 0)), words[1]
        best, own = None, [h for h in range(480) if all(ANS[h][q] == v for q, v in heard[0])]
        for g in langs:
            if possible(1, g):
                da, db = FAR[words[0]][BACK[g]], FAR[words[1]][g]
                for c in own:
                    e = RENAME[g][c]
                    if all(ANS[e][q] == v for q, v in heard[1]):
                        u, v_ = EDITS[a][c] + price * da, EDITS[b][e] + price * db
                        key = (u + v_, abs(u - v_), da + db) + size(c, g)
                        if best is None or key < best[0]:
                            best = key, c, g
        return best[1:]

    def ask(x, may_reopen, both):
        theirs, why = said(ANS[head[1 - x]], words[x]), 0
        own = [q for q in range(16 * x, 16 * x + 16) if q not in [k for k, _ in heard[x]]]
        if may_reopen:
            same = theirs == ANS[head[x]]
            agreed.append((same, same and said(truth[1 - x], words[x]) != truth[x]))
            new = nearest(x, langs, own) if reopen == 2 or (reopen == 1 and same) else None
            if new:
                head[x], words[x] = new
                why, theirs = 1, said(ANS[head[1 - x]], words[x])
        choice = [q for q in own if ANS[head[x]][q] != theirs[q]]
        if not choice:
            choice, why = [q for q in own if q not in CONSTANT] or own, 2
        if both and choose:
            left = [g for g in range(48) if possible(1, g)]                     # A-to-B dictionaries that are still possible
            called = {q: Counter(TURN[BACK[g] if x else g][q][0][0] for g in left) for q in own}
            score = {q: sum(n * n for n in c.values()) for q, c in called.items()}
            choice, why = [q for q in own if score[q] == min(score.values())], 6
        q = min(choice, key=looks[x].index)
        v = truth[x][q]
        heard[x].append((q, v))
        if both:
            r = TURN[BACK[sigma] if x else sigma][q][v]
            assert truth[1 - x][r[0]] == r[1]
            heard[1 - x].append(r)
            seen.append((r[0], q) if x else (q, r[0]))
        for z in (0, 1):
            if not fits(z, head[z], words[z]):
                head[z], words[z] = nearest(z, langs)
        log.append((why, q, v, *head, *words))

    def settle(answers_too, code):
        c, g = one_for_both()
        words[:] = BACK[g], g
        if answers_too:
            head[:] = c, RENAME[g][c]
        else:
            for z in (0, 1):
                if not fits(z, head[z], words[z]):
                    head[z] = nearest(z, [words[z]])[0]
        log.append((code, -1, -1, *head, *words))

    for part in range(3):
        for i in range(hands[part]):
            ask((i + (part == 1)) % 2, part > 0 and i == 0, False)
        if part < 2:
            ask(part, False, part in together)
            if middle:
                settle(middle == 2, 3 + middle)
    settle(True, 5)
    return log, ANS[head[0]] != truth[0] or ANS[head[1]] != truth[1], agreed


def draws(i, seed=2026, top=(1 << 64) - 1):
    """the numbers of run i: true circuit, first circuits, true dictionary, first dictionaries"""
    x, out = (seed * 1000003 + i * 0x632BE59BD9B4E019) & top, []
    for size in (480, 480, 480, 48, 48, 48):
        x = z = (x + 0x9E3779B97F4A7C15) & top
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & top
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & top
        out.append((z ^ (z >> 31)) % size)
    return out


def table(name, folder=HERE / 'results'):
    with (folder / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


if __name__ == '__main__':
    assert all(ANS[RENAME[l][j]] == said(ANS[j], l) for l in range(48) for j in range(480))     # moving the wires is the same as saying every answer again
    LOOKS = [[list(map(int, r[x].split())) for x in 'ab'] for r in table('looks', PARENT)]

    # with names both know to be the same, this is ../natural-agreement
    n = 0
    old = {'A': 'nothing / never', 'D': 'nothing / if agreed', 'E': 'joint answer / reopen', 'F': 'joint answer / never'}
    for (condition, _), g in groupby(table('steps', PARENT), key=lambda r: (r['condition'], r['run'])):
        g = list(g)
        if condition in old:
            w, a, b = (int(g[0][k]) for k in ('true_circuit', 'first_a', 'first_b'))
            log = play(old[condition], LOOKS[int(g[0]['looks'])], w, a, b, known=True)[0]
            assert [x[1:5] for x in log] == [(int(r['question'] or -1), int(r['answer'] or -1), int(r['head_a']), int(r['head_b'])) for r in g], (condition, g[0]['run'])
            n += 1
            if n % 20 == 0:                                                     # and there, seeing a place together changes nothing
                assert [x[1:5] for x in play(old[condition], LOOKS[int(g[0]['looks'])], w, a, b, known=True, together=(0, 1))[0]] == [x[1:5] for x in log]
    print('replayed', n, 'runs of natural-agreement: identical', flush=True)

    steps = {k: [tuple(int(r[c]) for c in ('why', 'question', 'answer', 'circuit_a', 'circuit_b', 'dictionary_a', 'dictionary_b')) for r in g] for k, g in groupby(table('steps'), key=lambda r: r['id'])}
    runs = table('runs')
    assert list(steps) == [r['id'] for r in runs] and {(r['setting'], r['way']) for r in runs} == {(s, f'{m} / {o}') for s in OPTIONS for m, o in (w.split(' / ') for w in {r['way'] for r in runs})}
    for r in runs:
        log, wrong, _ = play(r['way'], LOOKS[int(r['looks'])], *[int(r[k]) for k in ('true_circuit', 'first_a', 'first_b', 'true_dictionary', 'first_dictionary_a', 'first_dictionary_b')], **OPTIONS[r['setting']])
        assert log == steps[r['id']] and wrong == bool(int(r['wrong_at_the_end'])), r
    print('replayed', len(runs), 'runs,', sum(map(len, steps.values())), 'steps: identical', flush=True)

    n = 0
    for r in table('recount'):
        o, total = OPTIONS[r['setting']], Counter()
        for i in range(int(r['runs'])):
            w, a, b, g, ga, gb = draws(i)
            g = g if o.get('different', True) else 0
            _, wrong, agreed = play(r['way'], LOOKS[i % 400], w, a, b, g, *((ga, gb) if o.get('start') else (0, 0)), **o)
            total.update(runs=1, wrong=wrong, different=bool(g) or not o.get('different', True), wrong_different=wrong and (bool(g) or not o.get('different', True)))
            for k, (same, off) in enumerate(agreed, 1):
                total.update({f'agree_{k}': same, f'names_off_{k}': off})
        assert all(int(v) == total[k] for k, v in r.items() if k not in ('setting', 'way')), (r, total)
        n += total['runs']
    print('counted', n, 'runs again: every total identical', flush=True)

    for r, group in zip(table('best'), ([0], range(48), range(1, 48))):
        cells = defaultdict(Counter)
        for g in group:
            for a in ANS:
                b = said(a, g)
                cells[tuple(a[:16]), tuple(b[16:])][tuple(a), tuple(b)] += 1
        total = 480 * len(group)
        assert abs(100 - 100 * sum(max(c.values()) for c in cells.values()) / total - float(r['errors_left_pct'])) < 6e-5
        assert abs(100 * sum(sum(c.values()) for c in cells.values() if len(c) == 1) / total - float(r['settled_pct'])) < 6e-5
    print('worked out the best possible guess again: identical', flush=True)

    column = lambda way: 'wrong_' + way.replace(' / ', '_').replace(' ', '_')
    pairs = {s: list(g) for s, g in groupby(table('pairs'), key=lambda r: r['setting'])}
    conditions = {(r['setting'], r['way']): r for r in table('conditions')}
    assert set(pairs) == set(OPTIONS) and all(len(g) == 400 for g in pairs.values())
    for (s, way), r in conditions.items():
        n, wrong = (sum(int(p[k]) for p in pairs[s]) for k in ('runs', column(way)))
        assert n == int(r['runs']) and abs(100 * wrong / n - float(r['errors_left_pct'])) < 6e-5, (s, way)
    for r in table('effects'):
        d = [100 * (int(p[column(r['way'])]) - int(p[column(r['minus'])])) / int(p['runs']) for p in pairs[r['setting']]]
        m = sum(d) / 400
        assert abs(m - float(r['mean_points'])) < 6e-5 and abs((sum((x - m) ** 2 for x in d) / 399 / 400) ** .5 - float(r['standard_error'])) < 6e-5, r
        assert (sum(x < 0 for x in d), sum(x > 0 for x in d)) == (int(r['pairs_below_zero']), int(r['pairs_above_zero'])), r
    print('worked out', len(conditions), 'percentages and', len(table('effects')), 'differences again from the 400 pairs: identical')
