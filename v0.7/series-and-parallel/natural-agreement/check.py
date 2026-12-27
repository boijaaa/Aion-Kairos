"""Replay results/steps.csv event by event, count results/totals.csv again and work out results/effects.csv again, all with plain lists.
Looks at every circuit one by one. Does not use gcc, engine.c or run.py. Python 3.10+."""
import csv
import json
from itertools import combinations, groupby
from pathlib import Path

HERE = Path(__file__).resolve().parent
GATE1, GATE2 = list(combinations(range(4), 2)), list(combinations(range(5), 2))
PARTS = [(set(GATE1[j // 80]), set(GATE2[j // 8 % 10]), format(j % 8, '03b')) for j in range(480)]
PLACES = {'A': list(range(16)), 'B': list(range(16, 32))}                               # A sees what comes out, B tries whether an inner change can flip it
JOIN = {'E', 'F'}                                                                       # a joint answer in the middle
MAY_REOPEN = {'B': {1}, 'C': {2}, 'D': {1, 2}, 'E': {1, 2}}                             # in which half the next to speak may take another circuit


def answers(j):
    """0-15: what comes out for each input; 16-31: can flipping one inner gate change that"""
    one, two, kinds = PARTS[j]
    join = {'0': all, '1': any}

    def out(x, flip):
        z = [b == '1' for b in format(x, '04b')]
        z.append(join[kinds[0]](z[i] for i in one) != (flip == 1))
        return join[kinds[2]]([z[4], join[kinds[1]](z[i] for i in two) != (flip == 2)])
    return [int(out(x, 0)) for x in range(16)] + [int(out(x, 0) != out(x, 1) or out(x, 0) != out(x, 2)) for x in range(16)]


ANS = [answers(j) for j in range(480)]
CONSTANT = {q for q in range(32) if len({a[q] for a in ANS}) == 1}
EDITS = [[len(a[0] - b[0]) + len(a[1] - b[1]) + sum(x != y for x, y in zip(a[2], b[2])) for b in PARTS] for a in PARTS]


def play(condition, w, a0, b0, looks):
    """one run; returns the log, and for every reopening (event, agreed before, new disagreements, of them both had been wrong, partner was wrong)"""
    truth, head, open_, fits, log, opened, agreed = ANS[w], {'A': a0, 'B': b0}, set(range(32)), list(range(480)), [], [], []

    def ask(who, half=0):
        nonlocal fits
        partner = 'BA'['AB'.index(who)]
        same, why = ANS[head['A']] == ANS[head['B']], 'differ'
        agreed.append(same)
        if same and half in MAY_REOPEN.get(condition, ()):
            c = [h for h in fits if any(q in open_ and ANS[h][q] != ANS[head[who]][q] for q in PLACES[who])]
            if c:
                before = ANS[head[who]]
                head[who] = min(c, key=lambda h: (EDITS[head[who]][h], h))
                new = [q for q in range(32) if ANS[head[who]][q] != before[q]]
                why = 'reopen'
                opened.append([len(log) + 1, len(new), sum(before[q] != truth[q] for q in new)])
        choice = [q for q in PLACES[who] if q in open_ and ANS[head['A']][q] != ANS[head['B']][q]]
        if not choice:
            choice = [q for q in PLACES[who] if q in open_]
            choice, why = [q for q in choice if q not in CONSTANT] or choice, 'habit'
        q = min(choice, key=looks[who].index)
        if why == 'reopen':
            opened[-1].append(ANS[head[partner]][q] != truth[q])
        open_.discard(q)
        fits = [h for h in fits if ANS[h][q] == truth[q]]
        for z in 'AB':
            if ANS[head[z]][q] != truth[q]:
                head[z] = min(fits, key=lambda h: (EDITS[head[z]][h], h))
        log.append((who, 'look' if q < 16 else 'poke', why, str(q), str(truth[q]), str(head['A']), str(head['B'])))

    def join():
        a, b = head['A'], head['B']
        m = min(a, b) if ANS[a] == ANS[b] else min(fits, key=lambda h: (EDITS[h][a] + EDITS[h][b], abs(EDITS[h][a] - EDITS[h][b]), h))
        head.update(A=m, B=m)
        log.append(('AB', '', '', '', '', str(m), str(m)))
        agreed.append(None)

    for half, speakers in enumerate(('ABABAB', 'BABABA', 'ABAB')):
        for i, x in enumerate(speakers):
            ask(x, half if i == 0 else 0)
        if half < 2:
            ask('AB'[half])
            if condition in JOIN:
                join()
    join()
    return log, opened, agreed


def recount(condition, looks, step, size=24):
    """the same small set of cases as run.py: every kind of true circuit, every step-th pair of first beliefs"""
    kinds, runs = {}, 0
    for j, a in enumerate(ANS):
        kinds.setdefault(tuple(a), []).append(j)
    out = {f: [0] * size for f in ('both', 'one', 'none', 'differ', 'hit', 'hit2', 'agree', 'fresh', 'opened', 'found')}
    out.update(n=0, perfect=0, why=[[0] * 5 for _ in range(size)], times=[0] * 3)
    for k, (truth, alike) in enumerate(kinds.items()):
        weight = len(alike)
        for i in range(k * 7 % step, 480 * 480, step):
            a, b = divmod(i, 480)
            log, opened, agreed = play(condition, alike[0], a, b, looks)
            runs += 1
            out['n'] += weight
            out['times'][len(opened)] += weight
            for e, new, wrong, partner in opened:
                out['fresh'][e] += weight * new
                out['opened'][e] += weight * wrong
                out['found'][e] += weight * partner
            for e, row in enumerate([None] + log):
                if row and row[0] != 'AB':
                    q, why = int(row[3]), ('differ', 'reopen', 'habit').index(row[2])
                    wrong = 1 if why == 1 else (ANS[a][q] != truth[q]) + (ANS[b][q] != truth[q])
                    out['why'][e][why] += weight
                    out['hit'][e] += weight * (wrong > 0)
                    out['hit2'][e] += weight * (wrong == 2)
                    out['agree'][e] += weight * agreed[e - 1]
                if row:
                    a, b = int(row[5]), int(row[6])
                right = [(x == t) + (y == t) for x, y, t in zip(ANS[a], ANS[b], truth)]
                for f, r in (('both', 2), ('one', 1), ('none', 0)):
                    out[f][e] += weight * right.count(r)
                out['differ'][e] += weight * (ANS[a] != ANS[b])
            out['perfect'] += weight * (tuple(ANS[a]) == truth == tuple(ANS[b]))
    return out, runs


def table(name):
    with (HERE / 'results' / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


if __name__ == '__main__':
    csv.field_size_limit(10 ** 9)
    LOOKS = {r['id']: {'A': list(map(int, r['a'].split())), 'B': list(map(int, r['b'].split()))} for r in table('looks')}
    runs = events = 0
    for (condition, _), g in groupby(table('steps'), key=lambda r: (r['condition'], r['run'])):
        g = list(g)
        saved = [tuple(r[k] for k in ('speaker', 'kind', 'why', 'question', 'answer', 'head_a', 'head_b')) for r in g]
        r = g[0]
        assert play(condition, int(r['true_circuit']), int(r['first_a']), int(r['first_b']), LOOKS[r['looks']])[0] == saved, (condition, r['run'])
        runs, events = runs + 1, events + len(saved)
    print('replayed', runs, 'runs,', events, 'events: identical')
    runs = 0
    for r in table('totals'):
        again, n = recount(r['condition'], LOOKS[r['looks']], int(r['step']))
        assert again == json.loads(r['counted']), r['condition']
        runs += n
    print('counted', runs, 'runs again: every total identical')
    if (HERE / 'results' / 'effects.csv').exists():
        pairs, signs = table('pairs'), {'interaction D - B - C + A': {'D': 1, 'B': -1, 'C': -1, 'A': 1}, 'forced agreement x reopening (E - F) - (D - A)': {'E': 1, 'F': -1, 'D': -1, 'A': 1}}
        for r in table('effects'):
            weights = signs.get(r['difference']) or {r['difference'][0]: 1, r['difference'][-1]: -1}
            v = [sum(w * float(p[k]) for k, w in weights.items()) for p in pairs]
            m = sum(v) / len(v)
            assert abs(m - float(r['mean_points'])) < 1e-4 and abs((sum((x - m) ** 2 for x in v) / (len(v) - 1) / len(v)) ** .5 - float(r['standard_error'])) < 1e-4, r
            assert abs(sum(x < 0 for x in v) - int(r['pairs_below_zero'])) <= 1 and abs(sum(x > 0 for x in v) - int(r['pairs_above_zero'])) <= 1, r
        print('worked out', len(table('effects')), 'differences again from', len(pairs), 'pairs: identical')
