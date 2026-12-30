"""Rerun numerical experiments and re-aggregate frozen AI transcripts offline."""
import sys, csv, json, tempfile, shutil, subprocess
from pathlib import Path
base=Path(__file__).resolve().parent
def content(p):
    if p.suffix=='.json':
        return json.loads(p.read_text(encoding='utf-8-sig'))
    if p.suffix=='.csv':
        with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.reader(f))
    return p.read_text(encoding='utf-8')
def main():
    if not __debug__:raise RuntimeError('Please run without -O')
    with tempfile.TemporaryDirectory() as w:
        work=Path(w)/'bridge'
        shutil.copytree(base,work,ignore=shutil.ignore_patterns('logs','__pycache__','.venv','venv','Arise-Stimulus.html','.git'))
        for s in ['calc/sim.py','calc/diagnostics.py','calc/need.py','audit.py','report.py']:
            print('Running',s,flush=True)
            subprocess.run([sys.executable,'-B','-X','utf8',s],check=True,cwd=work)
        records=sorted((base/'logs').glob('*.csv'))+[base/'logs'/'models.json',base/'Arise-Stimulus.html']
        for p in records:
            if content(p)!=content(work/p.relative_to(base)):raise ValueError('Mismatch: '+p.name)
        print('Reproduction matched',len(records),'files.')
if __name__=='__main__':main()
