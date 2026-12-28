"""Read-only checks of the negation release. Never extract or run ZIP members."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

from collections import Counter
from csv import DictReader
from hashlib import sha256
from io import TextIOWrapper
from math import isclose
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
NAME = 'Aion-Kairos-Negation'
BASE = 'negation/'


def verify_files(z):
    names = z.namelist()
    assert len(names) == len(set(names)) == 47
    assert sum(m.file_size for m in z.infolist()) < 32 * 1024**2
    for m in z.infolist():
        p = PurePosixPath(m.filename)
        assert p.parts[0] == 'negation' and len(p.parts) > 1 and '..' not in p.parts
        assert str(p) == m.filename and '\\' not in m.filename and ':' not in m.filename
        assert (m.external_attr >> 16) & 0o170000 in (0, 0o100000)
    assert z.testzip() is None
    manifest = BASE + 'SHA256SUMS.txt'
    lines = z.read(manifest).decode().splitlines()
    hashes = {BASE + n: h for h, n in (s.split('  ', 1) for s in lines)}
    assert len(lines) == len(hashes) and set(hashes) == set(names) - {manifest}
    for name, h in hashes.items():
        data = z.read(name)
        assert sha256(data).hexdigest() == h, name
        if name.endswith('.py'):
            compile(data, name, 'exec')
    copies = {NAME + '.html': NAME + '.html', 'broad.csv': 'broad/results.csv',
              'repeat.csv': 'repeat/summary.csv', 'paired.csv': 'repeat/paired.csv',
              'language.csv': 'language/score.csv'}
    for table in ('effects', 'origins', 'binding', 'joint'):
        copies[table + '.csv'] = 'results/' + table + '.csv'
    for name, member in copies.items():
        assert (HERE / name).read_bytes() == z.read(BASE + member), name


def rows(z, table):
    with TextIOWrapper(z.open(BASE + table + '.csv'), encoding='utf-8', newline='') as f:
        yield from DictReader(f)


def near(x, y):
    assert isclose(float(x), float(y), abs_tol=1e-8), (x, y)


def verify_search(z):
    broad = {r['condition']: r for r in rows(z, 'broad/results')}
    for k, n in [('no_information', 264), ('reject_only', 263),
                 ('reject_different', 132), ('value_different', 132)]:
        assert int(broad[k]['circuit_pairs']) == 480**2 - (120 + 132 * 4 + 12 * 64)
        near(broad[k]['mean_types'], n)
        near(broad[k]['expected_type_checks'], (n + 1) / 2)
    assert int(broad['reject_different']['question_events']) == 2737152
    totals = Counter()
    checks = iter(rows(z, 'results/cases'))
    for i, row in enumerate(rows(z, 'input/cases')):
        case = next(checks)
        h, j, y, w = (int(row[k]) for k in ('old', 'alt', 'y', 'w'))
        pool = set(map(int, row['pool'].split()))
        assert {h, j, y} <= pool and h not in (j, y)
        assert (i, len(pool), w) == tuple(int(case[k]) for k in ('id', 'n', 'weight'))
        totals['count'] += 1
        totals['weight'] += w
        totals['both_wrong'] += j != y
        totals['none'] += w * len(pool)
        totals['reject'] += w * (len(pool) - 1)
        totals['reject_single'] += w * (len(pool) == 2)
        totals['drop_swap'] += w * (y == j)
        before, after = float(case['none_eq3']), float(case['reject_eq3'])
        totals['born'] += before < after
        totals['lost'] += before > after
        bits = h ^ y
        n = bits.bit_count()
        assert n == int(case['n_wrong'])
        totals['questions'] += n
        # At a disputed bit, reversing the wrong proposal can invert the whole filter.
        while bits:
            bit = bits & -bits
            bits ^= bit
            retained = sum(bool((x ^ h) & bit) for x in pool)
            swap = bool((j ^ h) & bit)
            totals['reason'] += w * retained / n
            totals['reason_single'] += w * (retained == 1) / n
            totals['excluded'] += w * swap / n
            totals['false_single'] += w * (swap and retained == len(pool) - 1) / n
            if j != y:
                totals['unique'] += w * swap / (2 * n)
                totals['single'] += w * (retained == 1) / (2 * n)
        if j != y:
            totals['source_weight'] += w
            n = (j ^ y).bit_count()
            bits = j ^ y
            while bits:
                bit = bits & -bits
                bits ^= bit
                totals['unique'] += w * bool((h ^ j) & bit) / (2 * n)
                retained = sum(bool((x ^ j) & bit) for x in pool)
                totals['single'] += w * (retained == 1) / (2 * n)
    assert next(checks, None) is None
    assert [totals[k] for k in ('count', 'weight', 'questions', 'both_wrong', 'source_weight',
                                'born', 'lost')] == [33525, 55892, 145978, 12390, 21625, 31, 51]
    e = {r['condition']: r for r in rows(z, 'results/effects') if r['population'] == 'all'}
    for k in ('none', 'reject', 'reason'):
        near(e[k]['types'], totals[k] / 55892)
        near(e[k]['single'], totals[k + '_single'] / 55892)
    for k in e['fact'].keys() - {'condition'}:
        assert e['fact'][k] == e['reason'][k]
    b = {r['action']: r for r in rows(z, 'results/binding') if r['population'] == 'main'}
    for k in ('excluded', 'false_single'):
        near(b['relative_swap'][k], totals[k] / 55892)
        near(b['absolute_swap'][k], 0)
    near(b['drop_swap']['excluded'], totals['drop_swap'] / 55892)
    o = {r['observable']: r for r in rows(z, 'results/origins') if r['condition'] == 'reason'}
    near(o['set']['unique'], totals['unique'] / 21625)
    center = sum(int(r['weight']) * float(r['reason_center_unique'])
                 for r in rows(z, 'results/source_cases'))
    near(o['center']['unique'], center / 21625)
    joint = {(r['identification'], r['one_type']): float(r['weight'])
             for r in rows(z, 'results/joint')}
    assert ('unique', 'single') not in joint
    near(joint['ambiguous', 'single'], totals['single'])
    near(joint['unique', 'multiple'], totals['unique'])
    near(sum(joint.values()), 21625)


def verify_repeat(z):
    keys = ('memory', 'tie', 'feedback')
    solved = Counter()
    for r in rows(z, 'repeat/distribution'):
        key = tuple(r[k] for k in keys)
        if int(r['steps']):
            assert int(r['period']) == 0
            solved[key, ''] += int(r['count'])
            solved[key, 'w_'] += int(r['w_count'])
        else:
            assert int(r['period']) >= 2
    assert len(solved) == 24
    for r in rows(z, 'repeat/summary'):
        key = tuple(r[k] for k in keys)
        for p, n in [('', 33525), ('w_', 55892)]:
            success = solved[key, p]
            assert success == int(r[p + 'solved']) == n - int(r[p + 'cycles'])
            near(r[p + 'rate'], success / n)
            if r['memory'] == 'all':
                assert success == n
    for r in rows(z, 'repeat/paired'):
        key = tuple(r[k] for k in keys)
        for p in ('', 'w_'):
            both = int(r[p + 'both'])
            assert both + int(r[p + 'reason_only']) == solved[key, p]
            assert both + int(r[p + 'reject_only']) == solved[key[:2] + ('reject',), p]
        if key == ('last', 'small', 'min_bit'):
            assert (int(r['reason_only']), int(r['reject_only'])) == (6630, 570)
    items = list(rows(z, 'language/score'))
    assert len(items) == len({(r['item'], r['question']) for r in items}) == 27
    assert all(r['correct'] == '1' and r['self_reference_hit'] == '0' for r in items)


if __name__ == '__main__':
    with ZipFile(HERE / (NAME + '.zip')) as archive:
        verify_files(archive)
        verify_search(archive)
        verify_repeat(archive)
    print('Verified the archive, public tables, search, attribution, and convergence results.')
