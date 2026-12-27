"""Independent replay of Q using the plain Python circuit model and the D starts."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
from itertools import groupby
from statistics import mean, stdev

import check

OUT = check.HERE / 'question-only' / 'results'


def read(name):
    with (OUT / f'{name}.csv').open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def replay():
    looks = {r['id']: {k: list(map(int, r[k.lower()].split())) for k in 'AB'} for r in check.table('looks')}
    starts = {r['run']: r for r in check.table('steps') if r['condition'] == 'D'}
    assert set(starts) == {str(i) for i in range(200)}
    steps = read('steps')
    assert len(steps) == 3800
    keys = ('speaker', 'kind', 'why', 'question', 'answer', 'head_a', 'head_b')
    for i, group in groupby(steps, key=lambda r: r['run']):
        r = starts.pop(i)
        rows = list(group)
        assert all(s[k] == r[k] for s in rows for k in ('looks', 'true_circuit', 'first_a', 'first_b'))
        log, _, _ = check.play('Q', int(r['true_circuit']), int(r['first_a']), int(r['first_b']), looks[r['looks']])
        assert log == [tuple(s[k] for k in keys) for s in rows], i
    assert not starts


def compare():
    pairs, base = read('pairs'), check.table('pairs')
    assert len(pairs) == len(base) == 400
    for i, (p, b) in enumerate(zip(pairs, base)):
        assert p['pair'] == b['pair'] == str(i)
        assert p['A_pct'] == b['A'] and p['D_pct'] == b['D']
        errors, n = int(p['Q_errors']), int(p['weighted_cases'])
        assert 0 <= errors <= n == 913994
        assert 100 * errors / n == float(p['Q_pct'])
    rates = {k: [float(r[k + '_pct']) for r in pairs] for k in 'AQD'}
    assert [i for i in range(400) if rates['Q'][i] >= rates['A'][i]] == [196]
    assert all(d < q for d, q in zip(rates['D'], rates['Q']))
    for r, (x, y) in zip(read('summary'), ('AQ', 'AD', 'QD'), strict=True):
        assert (r['from'], r['to']) == (x, y)
        left, right = rates[x], rates[y]
        diff = [a - b for a, b in zip(left, right)]
        assert [int(r[k]) for k in ('improved', 'tied', 'worse')] == [
            sum(d > 0 for d in diff), diff.count(0), sum(d < 0 for d in diff)]
        for key, expected in [('from_pct', mean(left)), ('to_pct', mean(right)),
                              ('gain_points', mean(diff)), ('paired_se_points', stdev(diff) / 20)]:
            assert abs(float(r[key]) - expected) < 1e-12
    a, q, d = (mean(rates[k]) for k in 'AQD')
    assert round(q, 4) == 3.0124 and round(100 * (a - q) / (a - d), 1) == 91.1
    print('Q verified on 200 runs, 3800 events, 400 order pairs and 3 paired comparisons')


if __name__ == '__main__':
    replay()
    compare()
