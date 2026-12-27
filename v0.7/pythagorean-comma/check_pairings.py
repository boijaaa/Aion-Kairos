"""Check the sampled groupings and the named standard errors without building the C engine."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
import math
from collections import Counter
from pathlib import Path

from run import PAIRING_DRAWS, sample_pairings


def grouping(unit):
    # Ignore the order of partners, the five pairs and the two singletons.
    assert len(unit) == 12
    groups = frozenset(frozenset(i for i, u in enumerate(unit) if u == label) for label in set(unit))
    assert sorted(map(len, groups)) == [1, 1, 2, 2, 2, 2, 2]
    assert all(len({p // 3 for p in group}) == len(group) for group in groups)
    return groups


def check():
    units = sample_pairings(PAIRING_DRAWS)
    counts = Counter(map(grouping, units))
    assert len(units) == 400 and len(counts) == 395
    assert Counter(counts.values()) == {1: 390, 2: 5}
    metrics = ['wrong_after', 'gone', 'made_sure', 'wrong_after_7_checks']
    columns = ['setting', 'pairing', 'runs'] + [name for m in metrics for name in (m, m + '_se')]
    with (Path(__file__).resolve().parent / 'results' / 'other_pairs.csv').open(encoding='utf-8', newline='') as f:
        data = csv.DictReader(f)
        assert data.fieldnames == columns, data.fieldnames
        rows = list(data)
    trials = {'480 circuits, one question each': 1000, '480 circuits, song section 1': 1000,
              '1200 circuits, song section 1': 240}
    assert sorted((r['setting'], r['pairing']) for r in rows) == sorted(
        (setting, pairing) for setting in trials for pairing in ('mod 7', 'other pairings'))
    for r in rows:
        assert int(r['runs']) == len(units) * trials[r['setting']]
        for m in metrics:
            se = float(r[m + '_se'])
            assert math.isfinite(se) and se >= 0, (r, m)
    print('Checked 400 draws, 395 distinct groupings and four named standard errors')


if __name__ == '__main__':
    check()
