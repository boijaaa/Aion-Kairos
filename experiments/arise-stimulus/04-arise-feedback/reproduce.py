"""Fresh-directory rerun with comparison. Install requirements.txt first."""
import csv,json,sys,subprocess,tempfile,shutil
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
def check(work):
    files=[p for p in (P/'logs').rglob('*') if p.is_file()]+[P/'Arise-Feedback.html']
    for p in files:
        t=work/p.relative_to(P)
        if p.suffix=='.npz':
            with np.load(p,allow_pickle=False) as a,np.load(t,allow_pickle=False) as b:
                assert a.files==b.files and all(np.array_equal(a[k],b[k]) for k in a)
        else:
            assert p.read_text(encoding='utf-8-sig')==t.read_text(encoding='utf-8-sig'),str(p)
    print('Reproduction matched',len(files),'files')
def main():
    if not __debug__:raise RuntimeError('Please run without -O')
    workers=int(sys.argv[1]) if len(sys.argv)>1 else 2
    with tempfile.TemporaryDirectory() as t:
        home=Path(t)/'check'
        home.mkdir()
        for p in [*P.glob('*.py'),P/'style.css']:shutil.copy(p,home/p.name)
        shutil.copytree(P/'arise',home/'arise',ignore=shutil.ignore_patterns('__pycache__'))
        for name in ['verify_core','study','recheck','adapt','analysis','report']:
            print(name,flush=True)
            subprocess.run([sys.executable,'-B','-X','utf8',name+'.py',str(workers)],cwd=home,check=True)
        check(home)
if __name__=='__main__':main()
