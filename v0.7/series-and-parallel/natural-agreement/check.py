"""Replay results/steps.csv event by event, count results/totals.csv again and work out results/effects.csv again, all with plain lists.
Looks at every circuit one by one. Does not use gcc, engine.c or run.py. Python 3.10+."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
import json
from collections import Counter
from math import exp, log
from statistics import mean, stdev
from itertools import combinations, groupby
from pathlib import Path

HERE = Path(__file__).resolve().parent
GATE1, GATE2 = list(combinations(range(4), 2)), list(combinations(range(5), 2))
PARTS = [(set(GATE1[j // 80]), set(GATE2[j // 8 % 10]), format(j % 8, '03b')) for j in range(480)]
PLACES = {'A': list(range(16)), 'B': list(range(16, 32))}                               # A sees what comes out, B tries whether an inner change can flip it
JOIN = {'E', 'F'}                                                                       # a joint answer in the middle
MAY_REOPEN = {'B': {1}, 'C': {2}, 'D': {1, 2}, 'E': {1, 2}, 'Q': {1, 2}}                             # in which half the next to speak may take another circuit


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
        prior = head[who]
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
        if condition == 'Q':       # restore the original circuit before receiving the answer
            head[who] = prior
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
                    wrong = 1 if why == 1 and condition != 'Q' else (ANS[a][q] != truth[q]) + (ANS[b][q] != truth[q])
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


def reopening_totals(counts, pairs, course):
    """Validate the full sweep's integer counts before pooling the 400 orders."""
    totals = {k: Counter() for k in 'ABCDEF'}
    fields = ['cases', 'errors', 'never', 'once', 'twice']
    fields += [f'{key}_{hand}' for hand in (7, 13)
               for key in ('agree', 'reopened', 'new', 'both_wrong', 'partner_wrong')]
    expected = [(k, i) for k in totals for i in range(400)]
    for row, (k, i) in zip(counts, expected, strict=True):
        assert list(row) == ['condition', 'pair', *fields], 'reopening_counts.csv columns'
        assert (row['condition'], row['pair']) == (k, str(i)), (k, i)
        t = {key: int(row[key]) for key in fields}
        n = t['cases']
        assert min(t.values()) >= 0 and n == 913994, (k, i)
        assert round(100 * t['errors'] / n, 5) == float(pairs[i][k]), (k, i)
        assert t['never'] + t['once'] + t['twice'] == n, (k, i)
        assert t['once'] + 2 * t['twice'] == t['reopened_7'] + t['reopened_13'], (k, i)
        for half, hand in enumerate((7, 13), 1):
            agree, r, new, wrong, found = (t[f'{key}_{hand}'] for key in
                                            ('agree', 'reopened', 'new', 'both_wrong', 'partner_wrong'))
            assert t['twice'] <= r <= agree <= n, (k, i, hand)
            if k in JOIN:
                assert agree == n, (k, i, hand)
            if half not in MAY_REOPEN.get(k, ()):
                assert r == 0, (k, i, hand)
            # Each reopening contributes at least the chosen question. Previously
            # answered questions cannot become new disagreements.
            assert found <= r and found <= wrong <= new and r - found <= new - wrong, (k, i, hand)
            assert new <= (32 - (hand - 1 + half)) * r, (k, i, hand)
        totals[k].update(t)

    for k, t in totals.items():
        for half, hand in enumerate((7, 13), 1):
            before = f"middle {half} " + ('AB' if k in JOIN else 'question')
            prior, = [r for r in course if r['condition'] == k and r['what'] == before]
            differ = 100 * (t['cases'] - t[f'agree_{hand}']) / t['cases']
            assert round(differ, 4) == float(prior['answers_differ_pct']), (k, before)
    return totals


def check_reopening(totals, times, reopening):
    """Recompute the 18 timing percentages and 48 reopening metrics from counts."""
    def compare(row, keys, values, source):
        assert list(row) == [*keys, *values], f'{source}.csv columns'
        for key, expected in keys.items():
            assert row[key] == expected, (source, keys, key, row[key])
        for key, expected in values.items():
            assert float(row[key]) == round(expected, 4), (source, keys, key, row[key], round(expected, 4))

    assert len(times) == 6 and len(reopening) == 6
    j = 0
    for row, (k, t) in zip(times, totals.items(), strict=True):
        n = t['cases']
        compare(row, {'condition': k},
                {key + '_pct': 100 * t[key] / n for key in ('never', 'once', 'twice')}, 'times')
        for half in sorted(MAY_REOPEN.get(k, ())):
            hand = (7, 13)[half - 1]
            agreed, r = t[f'agree_{hand}'], t[f'reopened_{hand}']
            new, wrong = t[f'new_{hand}'], t[f'both_wrong_{hand}']
            assert r > 0, (k, hand)
            compare(reopening[j], {'condition': k, 'half': str(half), 'hand': f'hand {hand}'}, {
                'agree_pct': 100 * agreed / n,
                'another_fits_pct_of_agreeing': 100 * r / agreed,
                'reopened_pct': 100 * r / n,
                'new_disagreements_per_reopening': new / r,
                'of_them_both_had_been_wrong': wrong / r,
                'of_them_both_had_been_right': (new - wrong) / r,
                'new_disagreements_per_run': new / n,
                'partner_was_wrong_pct': 100 * t[f'partner_wrong_{hand}'] / r,
            }, 'reopening')
            j += 1
    assert j == len(reopening)


def check_tables():
    sizes = dict(conditions=6, course=124, effects=11, looks=400, pairs=400,
                 ratios=6, reopening=6, reopening_counts=2400, steps=23600, times=6, totals=24)
    for name, n in sizes.items():
        assert len(table(name)) == n, name
    ids = [str(i) for i in range(400)]
    pairs = table('pairs')
    assert [r['pair'] for r in pairs] == ids
    assert [r['id'] for r in table('looks')] == ids
    totals = reopening_totals(table('reopening_counts'), pairs, table('course'))
    check_reopening(totals, table('times'), table('reopening'))
    print('Recomputed times.csv and reopening.csv from 2,400 order-level count rows')

    def earlier(name):
        with (HERE.parent / 'results' / (name + '.csv')).open(encoding='utf-8', newline='') as f:
            return list(csv.DictReader(f))

    prev = earlier('pairs') + earlier('pairs_new_pairs')
    assert [r['pair'] for r in prev] == ids
    for p, old in zip(pairs, prev):
        for k, key in [('A', 'question'), ('E', 'ab_reopen+2'), ('F', 'ab+2')]:
            assert p[k] == old[key], (p['pair'], k)
    for new, old in zip(table('looks'), earlier('looks'), strict=True):
        assert all(new[k] == old[k] for k in ('id', 'a', 'b')), new['id']

    # Rounding to five decimal places in pairs.csv still identifies the unique integer count.
    n = 913994
    def error(rate):
        actual = round(float(rate) * n / 100) * 100 / n
        assert 0 <= actual <= 100 and round(actual, 5) == float(rate), rate
        return actual

    values = {k: [error(p[k]) for p in pairs] for k in 'ABCDEF'}
    assert [r['condition'] for r in table('conditions')] == list(values)
    for r in table('conditions'):
        k = r['condition']
        v = values[k]
        assert int(r['pairs_of_looking_orders']) == 400 and int(r['cases']) == n * 400
        for name, value in [('errors_left_pct', mean(v)), ('standard_error_over_pairs', stdev(v) / 20),
                            ('first_100_pairs_pct', mean(v[:100])), ('new_300_pairs_pct', mean(v[100:]))]:
            assert round(value, 4) == float(r[name]), (k, name)
        last = [x for x in table('course') if x['condition'] == k and x['what'] == 'last AB']
        assert len(last) == 1 and last[0]['both_wrong'] == r['both_wrong_at_the_end']

    signs = {f'{x} - {y}': {x: 1, y: -1} for x, y in ('BA','CA','DA','EA','FA','DE','EF','DB','DC')}
    signs['interaction D - B - C + A'] = {'D': 1, 'B': -1, 'C': -1, 'A': 1}
    signs['forced agreement x reopening (E - F) - (D - A)'] = {'E': 1, 'F': -1, 'D': -1, 'A': 1}
    for r in table('effects'):
        weights = signs.pop(r['difference'])
        v = [sum(w * values[k][i] for k, w in weights.items()) for i in range(400)]
        for name, value in [('mean_points', mean(v)), ('standard_error', stdev(v) / 20),
                            ('smallest', min(v)), ('largest', max(v))]:
            assert round(value, 4) == float(r[name]), r
        counts = [sum(x < 0 for x in v), sum(x > 0 for x in v), v.count(0)]
        assert counts == [int(r[k]) for k in ('pairs_below_zero', 'pairs_above_zero', 'pairs_equal')], r

    def ratio(up, down):
        def estimate(i):
            def part(k):
                v = values[k]
                return log(mean(v)) if i is None else log((sum(v) - v[i]) / 399)
            return sum(map(part, up)) - sum(map(part, down))
        full = estimate(None)
        return exp(full), full, stdev(map(estimate, range(400))) * 399 / 20

    specs = [('B','A'), ('C','A'), ('D','A'), ('E','F'), ('D','E'), ('DA','BC')]
    for r, (x, y) in zip(table('ratios'), specs, strict=True):
        label = f'{x} / {y}' if len(x) == 1 else '(D x A) / (B x C)'
        assert r['ratio_of_means'] == label
        assert [round(v, 4) for v in ratio(x, y)] == [float(r[k]) for k in
                ('value', 'logarithm', 'standard_error_of_logarithm')], r
    comparison, _, se = ratio('DF', 'AE')
    print(f'400 paired IDs, A/E/F, 11 differences and 6 ratios verified. (D/A)/(E/F) = {comparison:.5f}, log SE {se:.5f}')


if __name__ == '__main__':
    csv.field_size_limit(10 ** 9)
    check_tables()
    LOOKS = {r['id']: {'A': list(map(int, r['a'].split())), 'B': list(map(int, r['b'].split()))} for r in table('looks')}
    runs = events = 0
    for (condition, _), g in groupby(table('steps'), key=lambda r: (r['condition'], r['run'])):
        g = list(g)
        saved = [tuple(r[k] for k in ('speaker', 'kind', 'why', 'question', 'answer', 'head_a', 'head_b')) for r in g]
        r = g[0]
        assert play(condition, int(r['true_circuit']), int(r['first_a']), int(r['first_b']), LOOKS[r['looks']])[0] == saved, (condition, r['run'])
        runs, events = runs + 1, events + len(saved)
    assert (runs, events) == (1200, 23600)
    print('replayed', runs, 'runs,', events, 'events: identical')
    runs = 0
    for r in table('totals'):
        again, n = recount(r['condition'], LOOKS[r['looks']], int(r['step']))
        assert again == json.loads(r['counted']), r['condition']
        runs += n
    assert runs == 50688
    print('counted', runs, 'runs again: every total identical')
