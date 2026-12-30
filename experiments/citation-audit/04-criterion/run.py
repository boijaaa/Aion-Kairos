"""Run from any directory after extracting. Python 3.10+ and NumPy."""
import subprocess,sys,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
def run(*args):subprocess.run([sys.executable,*args],check=True)
run('make.py')
run('evaluate.py','--prepare')
run('follow.py','ocean','sky','tree')
for name in ['baseline','ocean','tree','sky','ocean_2','tree_2','sky_2']:run('runrole.py',name)
run('stats.py')
run('validation.py')
