"""Learn again without any calibration material. Reproduce the entire run."""
import argparse,tempfile
from run import all_steps,ROOT
from shadow import check_shadow
from pathlib import Path
def replay(d):
    all_steps(d);check_shadow(d)
def compare(d):
    orig=ROOT/'results'
    def files(f):return {p.relative_to(f) for p in f.rglob('*') if p.is_file()}
    if files(d)!=files(orig):raise ValueError('output file names')
    bad=[str(k) for k in sorted(files(d)) if (d/k).read_bytes()!=(orig/k).read_bytes()]
    if bad:raise ValueError('different results '+', '.join(bad))
    print(f'PASS {len(files(d))} matching output files')
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path)
    d=ap.parse_args().out
    if d:
        d.mkdir(exist_ok=False,parents=True)
        replay(d)
    else:
        with tempfile.TemporaryDirectory() as root:
            dest=Path(root)/'results'
            replay(dest);compare(dest)
