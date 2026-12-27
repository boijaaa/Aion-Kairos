"""Check each standalone package, the published tables and cross-experiment comparisons."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
import hashlib
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
DIRS = sorted(ROOT.glob('[0-9][0-9]-*/'))
assert [p.name[:2] for p in DIRS] == [f'{n:02d}' for n in range(1, 9)]


def verify_archive(folder):
    package, = folder.glob('*.zip')
    with ZipFile(package) as z:
        names = z.namelist()
        assert len(names) == len(set(names)) and 'README-ja.md' in names
        assert z.testzip() is None, package
        for name in names:
            p = PurePosixPath(name)
            assert not p.is_absolute() and '..' not in p.parts
            if p.suffix == '.py':
                compile(z.read(name), name, 'exec')
        if 'SHA256SUMS.txt' in names:
            for line in z.read('SHA256SUMS.txt').decode().splitlines():
                expected, path = line.split('  ', 1)
                assert hashlib.sha256(z.read(path)).hexdigest() == expected, path
        for path in folder.iterdir():
            if path.suffix in {'.csv', '.html', '.lean'}:
                match, = [n for n in names if PurePosixPath(n).name == path.name]
                assert z.read(match) == path.read_bytes(), path
    print(folder.name, len(names), 'members checked')


def row(n, table, **keys):
    path = DIRS[n - 1] / (table + '.csv')
    with path.open(encoding='utf-8', newline='') as stream:
        result, = [r for r in csv.DictReader(stream)
                   if all(r[k] == v for k, v in keys.items())]
    return result


def pct(record, key='accuracy'):
    return round(100 * float(record[key]), 2)


def verify_results():
    full = row(1, 'transport', split='all', mode='replay')
    assert full['histories'] == full['equal_all_steps'] == '4857'
    reduced = row(1, 'transport', split='all', mode='uniform')
    strict = row(2, 'metrics', sample='78', method='strict')
    review = row(2, 'metrics', sample='78', method='review')
    learned = row(3, 'metrics', sample='original', method='risk_7pct')
    assert reduced['singleton_final'] == strict['singletons'] == learned['n'] == '2307'
    assert strict['errors'] == review['tp'] == learned['errors'] == '88'
    assert (strict['tp'], strict['fn'], review['fp']) == ('5', '83', '73')
    assert (learned['reviewed'], learned['tp'], learned['fp']) == ('161', '86', '75')
    changed = row(4, 'detection', group='switch')
    assert changed['found'] == changed['n'] == '144' and float(changed['median_delay']) == 24
    steady = row(4, 'detection', group='fixed')
    assert (steady['n'], steady['runs_with_alarm']) == ('72', '0')
    assert pct(row(5, 'novel', net='ordered', phase='193to384')) == 11.82
    survival = row(6, 'gate_summary', metric='surv8_difference')
    assert float(survival['low']) < 0 < float(survival['high'])
    def score(n, test, model):
        return row(n, 'performance', test=test, model=model, phase='first64')
    assert [pct(score(7, 'return', m)) for m in ('base', 'raw')] == [33.43, 34.68]
    for m, new in [('base', 'base'), ('raw', 'shared')]:
        for metric in ('accuracy', 'bits'):
            assert score(7, 'partial', m)[metric] == score(8, 'partial', new)[metric]
    for test, expected in [('partial', [30.78, 29.73, 31.77]), ('n15', [30.21, 28.86, 30.88])]:
        models = [score(8, test, m) for m in ('base', 'shared', 'local')]
        assert [pct(r) for r in models] == expected
        diff = row(8, 'performance_diff', test=test, phase='first64',
                   contrast='local minus shared', metric='accuracy')
        assert float(diff['low']) > 0 and int(diff['n']) == 24
        assert abs(float(models[2]['accuracy']) - float(models[1]['accuracy']) - float(diff['mean'])) < 1e-12
    rec = row(8, 'allocation', model='local', test='partial', source='all_pre', seen='32')
    assert (pct(rec, 'stable'), pct(rec, 'changed')) == (26.64, 14.45)
    assert pct(row(8, 'interventions', model='local', test='partial',
                   phase='first64', intervention='opposite')) == 28.05
    for k, expected in [('top', 32.13), ('random', 26.94), ('bottom', 21.21), ('none', 31.31)]:
        assert pct(row(8, 'single', model='local', split='partial', kind=k)) == expected
    for k, expected in [('random', [5.19, 4.10, 6.23]), ('none', [0.82, -0.01, 1.75])]:
        diff = row(8, 'single_diff', model='local', split='partial',
                   contrast='top minus ' + k, metric='accuracy')
        assert [pct(diff, key) for key in ('mean', 'low', 'high')] == expected
    print('Eight experiments and their headline comparisons verified.')


if __name__ == '__main__':
    for directory in DIRS:
        verify_archive(directory)
    verify_results()
