"""Verify the public package, ratings and numerical replays without writes."""
import csv
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

HERE = Path(__file__).resolve().parent
DATA = HERE / 'study'


def ratings(name):
    with (DATA / 'protocol' / name).open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 6
    return {(r['track'], int(r['from']), int(r['to'])): (int(r['level']), r['linked'])
            for r in rows}


def main():
    with ZipFile(HERE / 'Aion-Kairos-Autonomous-Research.zip') as archive:
        files = {p.relative_to(HERE).as_posix(): p for p in DATA.rglob('*')
                 if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'}
        assert sorted(archive.namelist()) == sorted(files)
        for name, path in files.items():
            assert archive.read(name) == path.read_bytes(), name
    scores = ratings('primary.csv')
    assert scores == ratings('review.csv')
    assert set(scores) == {(t, i, i+1) for t in 'ABC' for i in (1, 2)}
    passed = {k for k, (level, linked) in scores.items() if level >= 2 and linked == 'yes'}
    assert len(passed) == 5 and ('B', 1, 2) not in passed
    assert all(0 <= v[0] <= 2 for v in scores.values())
    subprocess.run([sys.executable, '-B', 'audit.py'], cwd=DATA, check=True)
    print(f'Checked {len(files)} files and six paired judgements.')


if __name__ == '__main__':
    main()
