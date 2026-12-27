"""Recompute all published tables in a temporary directory."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')
import csv
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
FILES = ('results', 'pairs', 'groups', 'leave_one_out', 'fixed_pair',
         'locality', 'families', 'exact7')


def read(path):
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.reader(f))


def verify():
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name in ('run.py', 'supplement.py', 'features.csv', 'ties.csv', 'repos.json'):
            shutil.copyfile(ROOT / name, work / name)
        for script in ('run.py', 'supplement.py'):
            subprocess.run([sys.executable, '-B', script], cwd=work, check=True)
        for table in FILES:
            name = table + '.csv'
            expected, actual = read(ROOT / name), read(work / name)
            assert len(expected) == len(actual), name
            for i, (a, b) in enumerate(zip(expected, actual), start=1):
                assert len(a) == len(b), (name, i)
                for j, (x, y) in enumerate(zip(a, b), start=1):
                    if x != y:
                        assert math.isclose(float(x), float(y), rel_tol=1e-12, abs_tol=1e-12), (name, i, j)
            print(name, len(actual) - 1, 'rows verified')


if __name__ == '__main__':
    verify()
