"""このフォルダのコピーの中で verify.py を動かす。保存してある結果は書き換えない。"""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as directory:
    copy = Path(directory) / 'distillation'
    shutil.copytree(Path(__file__).resolve().parent, copy, ignore=shutil.ignore_patterns('__pycache__'))
    raise SystemExit(subprocess.run([sys.executable, '-B', 'verify.py'], cwd=copy).returncode)
