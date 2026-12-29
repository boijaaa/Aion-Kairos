"""Repeat the blind discovery from the saved upstream policies in a clean dir."""
from pathlib import Path
import argparse,tempfile
from run import evaluate,ROOT
from extend import evaluate_tail

def reproduce(d):
    evaluate(d)
    evaluate_tail(d)
def compare(d):
    original=ROOT/'results'
    left={p.relative_to(original) for p in original.rglob('*') if p.is_file()}
    right={p.relative_to(d) for p in d.rglob('*') if p.is_file()}
    if left!=right:raise ValueError(str(left^right))
    bad=[str(p) for p in sorted(left) if (original/p).read_bytes()!=(d/p).read_bytes()]
    if bad:raise ValueError('files differ '+', '.join(bad))
    print(f'PASS. Matched {len(left)} files.')
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path)
    args=ap.parse_args()
    if args.out:
        args.out.mkdir(parents=True,exist_ok=False)
        reproduce(args.out)
    else:
        with tempfile.TemporaryDirectory() as root:
            out=Path(root)/'out'
            reproduce(out)
            compare(out)
