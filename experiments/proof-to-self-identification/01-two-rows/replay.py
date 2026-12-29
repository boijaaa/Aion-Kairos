"""Regenerate results in a temporary directory, then compare every output byte."""
import argparse,subprocess,sys,tempfile
from pathlib import Path

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--smt',action='store_true',help='also solve the 12 integer queries with Z3')
    args=parser.parse_args()
    root=Path(__file__).resolve().parent
    def execute(program,*options):
        subprocess.run([sys.executable,'-B',str(root/program),*options],check=True,cwd=root)
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d)
        for program in ['discover.py','validate.py','gates.py']:
            execute(program,'--out',tmp/'results')
        flag=[] if args.smt else ['--emit-only']
        execute('symbolic.py','--out',tmp/'smt',*flag)
        execute('link_proof.py','--out',tmp/'smt','--results',tmp/'results',*flag)
        compared=0
        for folder in ['results','smt']:
            old={p.name for p in (root/folder).iterdir() if p.is_file() and
                 (folder=='results' or args.smt or p.suffix=='.smt2')}
            new={p.name for p in (tmp/folder).iterdir() if p.is_file()}
            if old!=new: raise SystemExit('unexpected output set: '+str(old^new))
            for name in sorted(new):
                if (tmp/folder/name).read_bytes()!=(root/folder/name).read_bytes():
                    raise SystemExit('mismatch: '+name)
                compared+=1
        print(f'PASS: {compared} files reproduced. Solver ran: {args.smt}')
if __name__=='__main__': main()
