"""Recompute the file-level oracle and comparison counts from the recorded inputs."""
if not __debug__:
    raise SystemExit("Checks require assertions. Disable -O and PYTHONOPTIMIZE.")

import csv
import json
from collections import Counter
from itertools import product
from pathlib import Path

BASE = Path(__file__).resolve().parent
ALL = 15
BITS = (1, 2, 4, 8)


def controls(live, a, b):
    """A-first. If both sources were needed, check if B alone can take over."""
    selected = []
    probes = 0
    for bit in BITS:
        if live & bit:
            continue
        probes += 1
        if a & bit:
            selected.append(('A', bit))
            continue
        probes += 1
        if not b & bit:
            return False, probes, len({r for r, _ in selected}), probes, 0
        selected.append(('B', bit))
    used = len({r for r, _ in selected})
    extra = 0
    reduced = used
    if used == 2:
        for r, bit in selected:
            if r == 'A':
                extra += 1
                if not b & bit:
                    break
        else:
            reduced = 1
    return True, probes, used, probes + extra, reduced


def main():
    with (BASE / 'results/cases.csv').open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 4096
    counts = Counter()
    for row, masks in zip(rows, product(range(16), repeat=3)):
        live, a, b = masks
        assert tuple(int(row[k]) for k in ('live', 'a', 'b')) == masks
        ok = live | a | b == ALL
        # Any unbroken current component must be reused.
        need = ALL ^ live
        n = 0 if not need or not ok else 1 if live | a == ALL or live | b == ALL else 2
        assert int(row['actual']) == int(row['expected']) == ok
        assert int(row['sources']) == n and row['checked'] == '1'
        route = row['route']
        assert len(route) == 4
        for r, bit in zip(route, BITS):
            if bit & live:
                assert r == 'L'
            elif ok:
                assert r in ('A', 'B') and {'A': a, 'B': b}[r] & bit
            else:
                assert r == '?'
        assert len(set(route) & {'A', 'B'}) == n
        probes = int(row['probes'])
        assert (need.bit_count() if ok else 2) <= probes <= 2 * need.bit_count()
        success, greedy, used, revised, reduced = controls(*masks)
        assert success == ok and reduced == n
        assert (greedy, used) == (int(row['greedy_probes']), int(row['greedy_sources']))
        assert int(row['whole']) == (ALL in masks)
        counts.update(cases=1, unchanged=int(not need), restored=int(ok and need != 0),
                      held=int(not ok), wrong=0, used_both=int(n == 2),
                      whole=int(ALL in masks), saved_source=int(ok and used > n),
                      probes=probes, greedy_probes=greedy, revised_probes=revised)
    revised = counts.pop('revised_probes')
    assert dict(counts) == json.loads((BASE / 'results/summary.json').read_text(encoding='utf-8'))
    assert revised == 11038
    data = ''.join(r['route'] + r['probes'] + r['greedy_probes'] + r['whole'] for r in rows)
    template = (BASE / 'tools/template.html').read_text(encoding='utf-8')
    assert template.count('__DATA__') == 1
    assert template.replace('__DATA__', data) == (BASE / 'APTW-Report.html').read_text(encoding='utf-8')
    print(f"APTW: all {len(rows)} decisions, source counts and report rows verified. "
          f"Probes A-first / A-first with B check / APTW = "
          f"{counts['greedy_probes']} / {revised} / {counts['probes']}")


if __name__ == '__main__':
    main()
