"""Runs on Python 3.12 after installing the pinned packages."""
from pathlib import Path
import subprocess,sys
if __name__=='__main__':
    for filename in ['run.py','follow.py','analyze.py','audit.py','check.py']:
        subprocess.run([sys.executable,filename],cwd=Path(__file__).resolve().parent,check=True)
