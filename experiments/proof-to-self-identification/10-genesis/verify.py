"""Run from the distribution directory. No model calls. Recheck the saved observations."""
if not __debug__: raise SystemExit('Use Python without -O.')
from extra import *
import tempfile,subprocess
def read(path):
    with path.open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
def main():
    D=ROOT/'records'
    with tempfile.TemporaryDirectory() as temp:
        out=Path(temp)
        # The full replay includes both the mathematics and the blinding audits.
        if '--math' in sys.argv: subprocess.run([sys.executable,'-B',ROOT/'math/bridge_proof/generate.py','--check'],check=True)
        all_formulas(out)
        diagnose(out)
        more(out)
        from contrast import contrast
        contrast(out)
        by_run={r['run']:r for r in read(out/'diagnosis.csv')}
        logs=read(out/'replay.csv')
        assert sum(int(r['seq'])>0 for r in logs)==319
        assert all(r['inside']==r['outside'] for r in logs)
        assert all(r['left']=='113' for r in read(out/'progress.csv') if r['seq']=='0')
        assert all(int(r['twin_disagreement'])==0 for r in read(out/'basis.csv'))
        assert by_run['h2']['first_pass']=='69'
        assert by_run['h1']['pair256']=='23-27'
        assert by_run['h6']['pair20']=='2-3'
        rows=[]
        for h,i,j in [('h1',23,27),('h6',2,3),('h2',1,69),('h2',69,88)]:
            a=[json.loads(t) for t in (D/(h+'.jsonl')).read_text().splitlines()]
            e,v=a[i];f,w=a[j]
            diff=columns(encode(e))[0]^columns(encode(f))[0]
            rows.append(dict(run=h,first=i,next=j,label1=v,label2=w,changed_all=diff.bit_count(),
                    changed_feasible=(diff&ORD).bit_count(),codes=' '.join(str(q) for q in codes if diff>>q&1)))
        assert rows[0]['changed_all']==0 and rows[-1]['codes']=='106' and rows[-1]['changed_all']==1
        write(out,'pairs.csv',rows)
        rr=read(D/'ratings.csv')
        for r in rr:
            f=r['final_formula']
            if f.startswith('@'):f=json.loads((D/(r['run']+'.jsonl')).read_text().splitlines()[int(f[1:])])[0]
            assert check(f)==1
        assert len(rr)==9 and sum(r['access']=='one' for r in rr)==3
        assert sum(int(r['explicit_mechanism']) for r in rr)==2
        c0=columns(encode('(x2|(x0&(x4|x7)))'))[0]
        assert (c0^TRUE)&ORD==1<<106
        target=ROOT/'results'
        if '--new' in sys.argv:
            target=Path(sys.argv[sys.argv.index('--new')+1])
            target.mkdir(exist_ok=False,parents=True)
            for f in sorted(out.iterdir()):(target/f.name).write_bytes(f.read_bytes())
        assert sorted(p.name for p in target.iterdir())==sorted(p.name for p in out.iterdir())
        for f in sorted(out.iterdir()):assert f.read_bytes()==(target/f.name).read_bytes(),f.name
        print('Nine final formulas, 319 valid new submissions and',len(list(out.iterdir())),'output files verified.')
if __name__=='__main__':main()
