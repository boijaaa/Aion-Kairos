"""Reproduce all data in a fresh directory, then compare byte by byte."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
from benchmark import ROOT,compile_losses,make
import run,online,memory

def build(folder):
    run.collect(folder)
    scores=compile_losses(make())[0]
    online.cold(folder,scores)
    memory.test(folder,scores)
def files(folder):
    return {p.relative_to(folder):p.read_bytes() for p in folder.rglob('*') if p.is_file()}
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path)
    a=p.parse_args()
    if a.out:
        a.out.mkdir(exist_ok=False,parents=True)
        build(a.out)
    else:
        with TemporaryDirectory() as tmp:
            fresh=Path(tmp)/'results'
            build(fresh)
            src=files(ROOT/'results')
            dst=files(fresh)
            if src!=dst:
                raise ValueError([str(k) for k in src.keys()|dst.keys() if src.get(k)!=dst.get(k)])
            print(len(src),'files reproduced')
