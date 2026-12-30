"""Run in a disposable copy. Example: python replay.py A (or python replay.py for all)."""
from pathlib import Path
import os,sys,tempfile,subprocess,shutil,hashlib,csv,math
root=Path(__file__).resolve().parent
def verify(f,g):
 if f.read_bytes()==g.read_bytes():return 'identical'
 def eq(a,b):
  if a==b:return True
  try:return math.isclose(float(a),float(b),rel_tol=1e-10,abs_tol=1e-12)
  except ValueError:return False
 x=list(csv.reader(f.open(encoding='utf-8')));y=list(csv.reader(g.open(encoding='utf-8')))
 assert len(x)==len(y) and all(len(a)==len(b) and all(eq(v,w) for v,w in zip(a,b)) for a,b in zip(x,y)),(f.name,g.name)
 return 'numeric match'
def run(b):
 assert b in ['A','B','C']
 src=root/b
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp)
  shutil.copytree(src/'start',p/'start')
  for f in src.glob('*.py'):shutil.copyfile(f,p/f.name)
  for i in range(1,10):
   name=f'{i:02}'
   out=subprocess.run([sys.executable,'-B',name+'.py'],cwd=p,env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1'),stdout=subprocess.PIPE)
   out.check_returncode()
   print(b,name,verify(src/(name+'.csv'),p/(name+'.csv')),flush=True)
   for extra in src.glob(name+"_*.csv"):print(b,extra.name,verify(extra,p/extra.name),flush=True)
if __name__=='__main__':
 for b in sys.argv[1:] or 'ABC':run(b)
