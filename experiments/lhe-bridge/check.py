"""Run the analysis, enumeration and comparison in a temporary directory."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
RSSI = HERE.parent/'rssi-ordered-reachability'
INPUTS = {'module_replay.csv', 'features.csv'}


def check():
    expected = {f.name for f in HERE.glob('*.csv')} - INPUTS
    assert len(expected) == 6
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder)
        for name in INPUTS | {'bridge.py', 'verify.py', 'compare.py'}:
            shutil.copyfile(HERE/name, out/name)
        for cmd in (['bridge.py'], ['verify.py'], ['compare.py', str(RSSI)]):
            subprocess.run([sys.executable, '-B', *cmd], cwd=out, check=True)
        assert {f.name for f in out.glob('*.csv')} == expected | INPUTS
        for name in sorted(expected):
            assert (HERE/name).read_bytes() == (out/name).read_bytes(), name
    print('All six generated tables match.')


if __name__ == '__main__':
    check()
