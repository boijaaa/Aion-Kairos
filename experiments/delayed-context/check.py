"""Validate the archive and recount the paired comparisons, without executing ZIP members."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

from collections import Counter, defaultdict
from csv import DictReader
from hashlib import sha256
from io import TextIOWrapper
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
NAME = 'Aion-Kairos-Delayed-Context'
BASE = NAME + '/'


def verify_files(z):
    names = z.namelist()
    assert len(names) == len(set(names)) == 110 and z.testzip() is None
    for name in names:
        assert name.startswith(BASE) and '..' not in PurePosixPath(name).parts
        if name.endswith('.py'):
            compile(z.read(name), name, 'exec')
    sums = z.read(BASE + 'SHA256SUMS.txt').decode('utf8').splitlines()
    expected = {BASE + p: digest for digest, p in (s.split('  ', 1) for s in sums)}
    assert set(expected) == set(names) - {BASE + 'SHA256SUMS.txt'}
    assert sum(p.endswith('.npz') for p in names) == 80
    for name, digest in expected.items():
        assert sha256(z.read(name)).hexdigest() == digest, name
    html = NAME + '.html'
    assert z.read(BASE + html) == (HERE / html).read_bytes()
    for table in HERE.glob('*.csv'):
        assert table.read_bytes() == z.read(BASE + 'results/' + table.name), table


def rows(z, name):
    with TextIOWrapper(z.open(BASE + 'results/' + name + '.csv'), encoding='utf-8', newline='') as stream:
        yield from DictReader(stream)


def key(r):
    return tuple(r[k] for k in ['fold', 'seed', 'arm', 'id', 'target'])


def pairs(data, a, b):
    return Counter(r[a[0]][a[1]] + r[b[0]][b[1]] for r in data)


def verify_outcomes(z):
    full = [r for r in rows(z, 'standalone_targets') if r['schedule'] == 'native']
    assert len(full) == len({key(r) for r in full}) == 12038
    assert sum(int(r['late'][11]) for r in full) == 11750
    assert sum(int(r['resetC'][3]) for r in full) == 11752
    group = [r for r in full if r['late'][5:8] == '000']
    assert (len(group), len({key(r)[:-1] for r in group}), len({r['id'] for r in group}),
            len({r['pattern'] for r in group})) == (786, 730, 357, 212)
    assert pairs(group, ('late', 11), ('resetC', 3)) == {'00': 78, '01': 166, '10': 4, '11': 538}
    assert pairs(group, ('late', 15), ('first', 15)) == {'00': 235, '01': 45, '10': 18, '11': 488}
    assert pairs(group, ('late', 15), ('early', 15)) == {'00': 266, '01': 14, '10': 14, '11': 492}
    assert pairs(group, ('late', 11), ('late', 15)) == {'00': 216, '01': 28, '10': 64, '11': 478}
    ac = [r for r in group if r['arm'] in ('A', 'C')]
    assert pairs(ac, ('late', 11), ('clearH8', 11)) == {'00': 43, '01': 61, '10': 3, '11': 343}
    late = {key(r): r for r in group if '1' not in r['late'][8:]}
    assert len(late) == 194
    follow = defaultdict(dict)
    for r in rows(z, 'extension'):
        k = key(r)
        if k in late:
            assert r['late'] == late[k]['late'] and len(r['extra']) == 15
            assert int(r['repeat']) not in follow[k]
            follow[k][int(r['repeat'])] = r['extra']
    assert follow.keys() == late.keys() and all(set(v) == set(range(8)) for v in follow.values())
    never = [late[k] for k, trials in follow.items() if all('1' not in trace for trace in trials.values())]
    assert len(never) == 131 and sum(int(r['resetC'][3]) for r in never) == 76
    context = list(rows(z, 'v06_context'))
    assert len(context) == 84 and sum(int(r['correct_first_conflict']) for r in context) == 55
    assert all(r['late_all_correct'] == r['early_all_correct'] == '1' for r in context)


if __name__ == '__main__':
    with ZipFile(HERE / (NAME + '.zip')) as archive:
        verify_files(archive)
        verify_outcomes(archive)
    print('Delayed context: archive, public tables and paired outcomes verified.')
