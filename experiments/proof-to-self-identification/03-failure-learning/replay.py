"""Recreate the experiment without reading old results, compare outputs."""
import argparse,tempfile
from pathlib import Path
import experiment,population,verify
from laboratory import ROOT

def build(folder,external):
    experiment.main(folder)
    population.main(folder)
    verify.main(folder)
    if external:
        import external_check
        external_check.main(folder)
def files(path,external):
    return {p.relative_to(path):p.read_bytes() for p in path.rglob('*') if p.is_file()
            and (external or 'external' not in p.relative_to(path).parts)}
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--external',action='store_true',help='also perform post-hoc Z3 checks')
    p.add_argument('--out',type=Path,help='new directory for fresh results without comparison')
    opt=p.parse_args()
    if opt.out:
        opt.out.mkdir(exist_ok=False,parents=True)
        build(opt.out,opt.external)
    else:
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)/'generated'
            build(out,opt.external)
            a=files(ROOT/'results',opt.external)
            b=files(out,opt.external)
            if a!=b: raise ValueError([str(k) for k in a.keys()|b.keys() if a.get(k)!=b.get(k)])
            print('PASS',len(b),'files reproduced')
