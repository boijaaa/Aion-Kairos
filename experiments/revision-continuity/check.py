"""Validate the packages and recompute headline comparisons from per-run rows."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
from pathlib import Path, PurePosixPath
from statistics import mean
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
FIRST = ROOT / '01-nested-revision'
SECOND = ROOT / '02-nested-revision-rewards'
THIRD = ROOT / '03-operator-continuity'


def package(folder, name):
    with ZipFile(folder / (name + '-repro.zip')) as z:
        members = z.namelist()
        assert len(set(members)) == len(members)
        assert z.testzip() is None
        for entry in members:
            p = PurePosixPath(entry)
            assert p.parts[0] == name and '..' not in p.parts
            if p.suffix == '.py':
                compile(z.read(entry), entry, 'exec')
        for path in ('README.md', 'requirements.txt', 'check.py', 'reproduce.py'):
            assert name + '/' + path in members
        for path in folder.glob('*.csv'):
            assert path.read_bytes() == z.read(name + '/results/' + path.name), path
        report = folder / (name + '-ja.html')
        assert report.read_text(encoding='utf-8').startswith('<!doctype html>')
        if name + '/' + report.name in members:
            assert report.read_bytes() == z.read(name + '/' + report.name)


def rows(path, count, **where):
    with path.open(encoding='utf-8', newline='') as f:
        selected = [r for r in csv.DictReader(f)
                    if all(r[k] == str(v) for k, v in where.items())]
    assert len(selected) == count, (path, where, len(selected))
    assert sorted(int(r['run']) for r in selected) == list(range(count))
    return selected


def average(data, column, scale=100):
    return round(scale * mean(float(r[column]) for r in data), 2)


def main():
    package(FIRST, 'Nested-Revision')
    package(SECOND, 'Nested-Revision-Rewards')
    package(THIRD, 'Operator-Continuity')
    data = rows(FIRST / 'policy.csv', 48, threshold=60, b=64, m=8, f=0)
    for r in data:
        for kind in ('change', 'return'):
            fraction = int(r['nested_' + kind]) / int(r['n_' + kind])
            assert abs(fraction - float(r['p_inside_' + kind])) < 1e-10
    assert [average(data, k) for k in ('p_inside_change', 'p_inside_return', 'p_any')] == [29.22, 27.15, 16.78]
    for key, switch, gain in zip('ABCDEF', [11.61, 12.19, 11.91, 26.90, 31.10, 28.87],
                                  [182.13, 179.43, 185.94, 288.80, 244.86, 272.82]):
        data = rows(SECOND / 'runs.csv', 48, key=key)
        assert average(data, 'switch_rate', 1) == switch
        assert average(data, 'discovery', 1000) == gain
        assert all(abs(int(r['switches']) * 1000 / 65536 - float(r['switch_rate'])) < 1e-10 for r in data)
    for count, two, linked in [(2080, 14.70, 12.35), (8320, 14.26, 29.54), (33280, 14.45, 79.25)]:
        for gap, expected in [(512, two), (8, linked)]:
            data = rows(THIRD / 'budget.csv', 256, condition='learned', total=count, gap=gap)
            assert average(data, 'rate') == expected
            assert all(int(r['waves']) * int(r['n_min']) == count == int(r['waves']) * int(r['n_max']) for r in data)
    print('Verified 3 packages, tables and headline contrasts.')


if __name__ == '__main__':
    main()
