import tempfile,argparse
from train import ROOT,Path,train
from evaluate import evaluate
from reversal import reversal
def run(dest,workers):
    train(dest,workers);evaluate(dest);reversal(dest,workers)
def compare(d):
    ref=ROOT/'results'
    def files(p):return {f.name for f in p.iterdir() if f.is_file()}
    if files(d)!=files(ref):raise ValueError('unexpected output names')
    bad=[name for name in sorted(files(ref)) if (d/name).read_bytes()!=(ref/name).read_bytes()]
    if bad:raise ValueError('mismatch '+str(bad))
    print('PASS',len(files(ref)),'outputs match')
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path)
    ap.add_argument('--workers',type=int,default=4)
    args=ap.parse_args()
    if args.out:
        args.out.mkdir(exist_ok=False,parents=True)
        run(args.out,args.workers)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/'data'
            run(dest,args.workers);compare(dest)
