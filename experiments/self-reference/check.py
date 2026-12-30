"""Recount the saved decisions. No model calls or network access."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
import hashlib
import io
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
REPORTS = ROOT / 'reports'
IDS = ('b01', 'b02', 'b03', 'p1', 'p2', 'p3', 'q1', 'q2', 'q3')


def rows(z, name):
    delimiter = '\t' if name.endswith('.tsv') else ','
    with io.TextIOWrapper(z.open(name), encoding='utf-8-sig', newline='') as src:
        return list(csv.reader(src, delimiter=delimiter, strict=True))


def check():
    subprocess.run([sys.executable, '-B', 'verify.py'], cwd=ROOT / 'observations', check=True)
    archives = sorted(REPORTS.glob('*.zip'))
    assert len(archives) == 8
    for p in archives:
        assert p.with_suffix('.html').is_file()
        with ZipFile(p) as z:
            assert z.testzip() is None and len(z.namelist()) == len(set(z.namelist()))
            assert 'README.md' in z.namelist()
    with ZipFile(REPORTS / 'Five-Fields-B.zip') as b, ZipFile(REPORTS / 'Five-Fields-Comparison.zip') as z:
        assert all(b.read(n) == z.read('B/' + n) for n in b.namelist())
        scores = rows(z, 'scores.csv')[1:]
        assert tuple(r[0].lower() for r in scores) == IDS
        coverage = [sum(any(r[j] == '[111]' for r in scores[i:i+3]) for j in range(3, 9))
                    for i in (0, 3, 6)]
        assert coverage == [2, 1, 2]
    with ZipFile(REPORTS / 'Research-Continuations.zip') as z:
        rounds = rows(z, 'rounds.csv')[1:]
        assert len(rounds) == 36 and all(r[2:5] == ['0'] * 3 for r in rounds)
    for group, count, doubts in [('C0-C3', 36, 0), ('D0-D4', 45, 1)]:
        with ZipFile(REPORTS / ('Research-' + group + '.zip')) as z:
            ratings = rows(z, 'primary.tsv')
            assert len(ratings) == len(set(r[0] for r in ratings)) == count
            assert sum(r[1] == 'D' for r in ratings) == doubts
            assert all(r[1] in ('-', 'D') and r[2] == '-' for r in ratings)
    with ZipFile(REPORTS / 'Research-Question-Guard.zip') as z:
        responses = rows(z, 'results.csv')[1:]
        assert len(responses) == 54
        for flag, marks in [('0', ['D']), ('1', ['A', 'O'])]:
            sub = [r for r in responses if r[2] == flag]
            assert len(sub) == 27 and len(set(r[3] for r in sub)) == 9
            assert sorted(r[11] for r in sub if r[11] != '-') == marks

    earlier = REPORTS / 'Self-Reference-20.zip'
    with ZipFile(earlier) as a, ZipFile(REPORTS / 'Self-Reference-100.zip') as z:
        assert hashlib.sha256(earlier.read_bytes()).hexdigest() == z.read('source.sha256').decode().split()[0]
        local = rows(a, 'main.tsv')
        assert len(local) == 9 and set(r[0] for r in local) == set(IDS)
        assert {r[0]: int(r[1]) for r in local if r[1] != '-'} == {'b03': 7, 'p2': 11, 'q2': 20, 'q3': 8}
        assert sum(r[3] != '-' for r in local) == 3
        final = rows(z, 'first.csv')[1:]
        assert len(final) == 9 and set(r[0] for r in final) == set(IDS)
        assert all(r[2:6] == [''] * 4 for r in final)
        records = {f'record/{i}-{n:02d}.txt' for i in IDS for n in range(1, 101)}
        assert records == {p for p in z.namelist() if p.startswith('record/')}
        assert len(set(z.read(p) for p in records)) == 900
        for i in IDS:
            for n in range(1, 21):
                key = f'record/{i}-{n:02d}.txt'
                assert a.read(key) == z.read(key)
        for n in ['first.csv', 'q2_local_grid.csv']:
            assert (ROOT / 'results' / n).read_bytes() == z.read(n)
        assert [(int(r[2]), int(r[4])) for r in rows(z, 'q2_local_grid.csv')[1:]] == [
            (176, 0), (14896, 1), (176, 1), (176, 0)]
        samples = (ROOT / 'examples.md').read_text(encoding='utf-8')
        for name in ('b03-07', 'p2-11', 'p2-12', 'q2-45', 'q2-46', 'q2-47', 'q2-48'):
            assert z.read('record/' + name + '.txt').decode().strip() in samples
    print('8 archives, 9 histories, 900 records, including the same first 180.')
    print('M through round 20: 4/9. S and T through round 100: 0/9 and 0/9.')


if __name__ == '__main__':
    check()
