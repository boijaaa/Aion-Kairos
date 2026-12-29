from timing import fit, evaluate, timing, ROOT
from pathlib import Path
import tempfile,argparse
def rerun(out,n):
    fit(out,n)
    evaluate(out)
    timing(out,n)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path)
    ap.add_argument('--workers',type=int,default=4)
    z=ap.parse_args()
    if z.out:
        z.out.mkdir(exist_ok=False,parents=True)
        rerun(z.out,z.workers)
    else:
        with tempfile.TemporaryDirectory() as path:
            out=Path(path)/'check'
            rerun(out,z.workers)
            ref=ROOT/'results'
            def files(p):return {s.name for s in p.iterdir() if s.is_file()}
            if files(ref)!=files(out):raise ValueError('unexpected output names')
            errors=[s for s in sorted(files(ref)) if (ref/s).read_bytes()!=(out/s).read_bytes()]
            if errors:raise ValueError(errors)
            print('PASS',len(files(ref)),'files reproduced')
