"""End-to-end local reproduction. Generated files live in an empty temporary directory."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys,subprocess,argparse
ROOT=Path(__file__).resolve().parent

def call(*args):
    subprocess.run([sys.executable,'-B',*map(str,args)],cwd=ROOT,check=True)

def main():
    a=argparse.ArgumentParser()
    a.add_argument('--workers',type=int,default=4)
    a.add_argument('--cached',action='store_true',help='use the recorded proof stream without a solver')
    opt=a.parse_args()
    with TemporaryDirectory() as work:
        for folder,script in [('results','run.py'),('choice','choose.py')]:
            target=Path(work)/folder
            flags=['--live'] if folder=='results' and not opt.cached else []
            call(script,'--out',target,'--workers',opt.workers,*flags)
            call('analyze.py',target)
            if folder=='choice':call('probes.py',target)
            paths={p.name for p in target.iterdir()}
            if paths!={p.name for p in (ROOT/folder).iterdir()}:raise ValueError('output inventory')
            for f in paths:
                if (target/f).read_bytes()!=(ROOT/folder/f).read_bytes():raise ValueError((folder,f))
            print(folder,len(paths),'outputs match byte for byte',flush=True)
    call('check.py')

if __name__=='__main__':main()
