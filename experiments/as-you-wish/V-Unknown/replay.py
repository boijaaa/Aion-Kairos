"""Repeat bird calculations in temporary folders, comparing their printed outputs."""
from pathlib import Path
import subprocess,sys,os,tempfile,shutil
steps={'A':'exp1 exp2 exp3 follow1 follow2 follow3 follow4','B':'baseline probe match diagnose schedule','C':'original changed follow1 follow2 follow3 follow4'}
def main():
 for b,scripts in steps.items():
  with tempfile.TemporaryDirectory() as d:
   for f in Path(b).glob('*.py'):shutil.copy(f,d)
   shutil.copy(b+'/public.csv',d)
   for i,script in enumerate(scripts.split()):
    if i=={'A':3,'B':2,'C':2}[b]:shutil.copy(b+'/batch.csv',d)
    name=script.replace('exp','result') if b=='A' else script
    got=subprocess.check_output([sys.executable,'-B',script+'.py'],cwd=d,env=dict(os.environ,OPENBLAS_NUM_THREADS='1')).decode().strip()
    ref=Path(b,name+'.txt').read_text().strip()
    print(b,script,'MATCH' if got==ref else 'DIFFERENT',flush=True)
    if got!=ref: print(got[:150],ref[:150])
   if b=='C':
    for f in Path(b).glob('new_*.csv'):
     assert (Path(d)/f.name).read_bytes()==f.read_bytes()
if __name__=='__main__':main()
