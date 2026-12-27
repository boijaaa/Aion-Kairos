"""Replay results/steps.csv event by event and count results/totals.csv again with plain lists, looking at every circuit one by one. Does not use gcc, engine.c or run.py. Python 3.10+."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
import json
from itertools import combinations, groupby
from pathlib import Path

HERE = Path(__file__).resolve().parent
GATE1, GATE2 = list(combinations(range(4), 2)), list(combinations(range(5), 2))
PARTS = [(set(GATE1[j // 80]), set(GATE2[j // 8 % 10]), format(j % 8, '03b')) for j in range(480)]
PLACES = {'look': list(range(16)), 'poke': list(range(16, 32))}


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
    kind, *more = condition.split('/')
    swap, late = 'swap' in more, 'after' in more
    first, second = ('B', 'A') if any('b_first' in m for m in more) else ('A', 'B')
    truth, head, open_, fits, log = ANS[w], {'A': a0, 'B': b0}, set(range(32)), list(range(480)), []
    differ = lambda qs: [q for q in qs if q in open_ and ANS[head['A']][q] != ANS[head['B']][q]]
    useful = lambda qs: [q for q in qs if q not in CONSTANT] or qs

    def hear(who, why, q):
        nonlocal fits
        open_.discard(q)
        fits = [h for h in fits if ANS[h][q] == truth[q]]
        for z in 'AB':
            if ANS[head[z]][q] != truth[q]:
                head[z] = min(fits, key=lambda h: (EDITS[head[z]][h], h))
        log.append((who, 'look' if q < 16 else 'poke', why, str(q), str(truth[q]), str(head['A']), str(head['B'])))

    def ask(who, way, reopen=False):
        why, choice = 'differ', differ(PLACES[way])
        if reopen and not differ(range(32)):
            c = [h for h in fits if any(q in open_ and ANS[h][q] != ANS[head[who]][q] for q in PLACES[way])]
            if c:
                head[who] = min(c, key=lambda h: (EDITS[head[who]][h], h))
                why, choice = 'reopen', differ(PLACES[way])
        if not choice:
            why, choice = 'habit', useful([q for q in PLACES[way] if q in open_])
        hear(who, why, min(choice, key=looks[who].index))

    def join():
        a, b = head['A'], head['B']
        m = min(a, b) if ANS[a] == ANS[b] else min(fits, key=lambda h: (EDITS[h][a] + EDITS[h][b], abs(EDITS[h][a] - EDITS[h][b]), h))
        head.update(A=m, B=m)
        log.append(('AB', '', '', '', '', str(m), str(m)))

    own = {'A': 'look', 'B': 'poke'}
    crossed = {'A': 'poke', 'B': 'look'} if swap else own
    for section, way, asker in (('ABABAB', own, first), ('BABABA', crossed, second), ('ABAB', own, None)):
        fresh = 'reopen' in kind and section != 'ABABAB' and not late                   # the next to speak after AB may take another circuit
        for i, x in enumerate(section):
            ask(x, way[x], fresh and i == 0)
        if asker is None:
            join()
        elif kind == 'question':
            ask(asker, own[asker])
        elif kind == 'together':
            same = [q for q in open_ if ANS[head['A']][q] == ANS[head['B']][q]]
            if any('own_range' in m for m in more):
                hear(asker, 'together', min(useful([q for q in same if q in PLACES[own[asker]]] or same), key=looks[asker].index))
            else:
                hear(asker, 'together', min(useful(same), key=looks['shared'].index))
        elif kind.endswith('+2') and late:
            join()
            ask(asker, own[asker], 'reopen' in kind)
        else:
            if kind.endswith('+2'):
                ask(asker, own[asker])
            join()
    return log


def table(name):
    with (HERE / 'results' / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def recount(condition, looks, step, size=24):
    """the same small set of cases as run.py: every kind of true circuit, every step-th pair of first beliefs"""
    kinds = {}
    for j, a in enumerate(ANS):
        kinds.setdefault(tuple(a), []).append(j)
    out, runs = {f: [0] * size for f in ('both', 'one', 'none', 'differ', 'hit', 'hit2')}, 0
    out.update(n=0, perfect=0, why=[[0] * 5 for _ in range(size)])
    for k, (truth, same) in enumerate(kinds.items()):
        weight = len(same)
        for i in range(k * 7 % step, 480 * 480, step):
            a, b = divmod(i, 480)
            log = play(condition, same[0], a, b, looks)
            runs += 1
            out['n'] += weight
            for e, row in enumerate([None] + log):
                if row and row[0] != 'AB':
                    q, why = int(row[3]), ('differ', 'reopen', 'habit', 'together').index(row[2])
                    wrong = 1 if why == 1 else (ANS[a][q] != truth[q]) + (ANS[b][q] != truth[q])     # after a change of circuit exactly one of the two is wrong
                    out['why'][e][why] += weight
                    out['hit'][e] += weight * (wrong > 0)
                    out['hit2'][e] += weight * (wrong == 2)
                if row:
                    a, b = int(row[5]), int(row[6])
                right = [(x == t) + (y == t) for x, y, t in zip(ANS[a], ANS[b], truth)]
                for f, r in (('both', 2), ('one', 1), ('none', 0)):
                    out[f][e] += weight * right.count(r)
                out['differ'][e] += weight * (ANS[a] != ANS[b])
            out['perfect'] += weight * (tuple(ANS[a]) == truth == tuple(ANS[b]))
    return out, runs


if __name__ == '__main__':
    csv.field_size_limit(10 ** 9)
    ids = [str(i) for i in range(400)]
    assert [r['id'] for r in table('looks')] == ids
    assert [r['pair'] for r in table('pairs')] == ids[:100]
    assert [r['pair'] for r in table('pairs_new_pairs')] == ids[100:]
    LOOKS = {r['id']: {'A': list(map(int, r['a'].split())), 'B': list(map(int, r['b'].split())), 'shared': list(map(int, r['shared'].split()))} for r in table('looks')}
    runs = events = 0
    for (condition, _), g in groupby(table('steps'), key=lambda r: (r['condition'], r['run'])):
        g = list(g)
        saved = [tuple(r[k] for k in ('speaker', 'kind', 'why', 'question', 'answer', 'head_a', 'head_b')) for r in g]
        r = g[0]
        assert play(condition, int(r['true_circuit']), int(r['first_a']), int(r['first_b']), LOOKS[r['looks']]) == saved, (condition, r['run'])
        runs, events = runs + 1, events + len(saved)
    assert (runs, events) == (1040, 20720)
    print('replayed', runs, 'runs,', events, 'events: identical')
    runs = 0
    for r in table('totals'):
        again, n = recount(r['condition'], LOOKS[r['looks']], int(r['step']))
        assert again == json.loads(r['counted']), r['condition']
        runs += n
    assert runs == 54912
    print('counted', runs, 'runs again: every total identical')
