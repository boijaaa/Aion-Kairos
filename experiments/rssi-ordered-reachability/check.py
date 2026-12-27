"""Regenerate and verify the published tables without modifying the checkout."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
INPUTS = {'features.csv', 'ties.csv'}


def check():
    outputs = {p.name for p in ROOT.glob('*.csv')} - INPUTS
    assert len(outputs) == 8
    with TemporaryDirectory() as folder:
        work = Path(folder)
        for name in INPUTS | {'run.py', 'verify.py'}:
            shutil.copyfile(ROOT / name, work / name)
        for script in ('run.py', 'verify.py'):
            subprocess.run([sys.executable, '-B', script], cwd=work, check=True)
        assert {p.name for p in work.glob('*.csv')} == outputs | INPUTS
        for name in sorted(outputs):
            assert (ROOT / name).read_bytes() == (work / name).read_bytes(), name
        print('Verified all eight output tables.')


if __name__ == '__main__':
    check()
