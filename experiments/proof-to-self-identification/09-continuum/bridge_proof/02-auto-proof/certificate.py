"""Machine-produce and independently check linear contradiction witnesses.
The interface starts at the max-of-linear prices certified by Bellman. This
module is entirely standard-library Python. The 3 coordinates are the sorted
non-unanimous surpluses divided by the positive threshold j. Every affine
form is (coefficients..., constant). A constraint (form,strict) means
form > 0 if strict else form >= 0. No numerical tolerances are used.
"""
from itertools import product
from pathlib import Path
import argparse,json
from math import gcd
from collections import Counter
from distance import graph
from verify import evaluate,check,witness

def combine(a,r,b,s):
    return tuple(r*x+s*y for x,y in zip(a,b))
def diff(a,b): return combine(a,1,b,-1)
def neg(a): return tuple(-x for x in a)
UNIT=(0,0,0,1)
X,Y,Z=(1,0,0,0),(0,1,0,0),(0,0,1,0)
E=(-1,-1,-1,0)

def search(rows):
    # Exact Fourier-Motzkin elimination with nonnegative integer witnesses.
    eqs=[(f,strict,{i:1}) for i,(f,strict) in enumerate(rows)]
    for t in range(4):
        keep={}
        for f,st,pr in eqs:
            if not any(f[:3]):
                if f[3]<0 or (f[3]==0 and st): return sorted(pr.items())
                continue
            d=gcd(*f)
            norm=tuple(x//d for x in f)
            if norm not in keep or st>keep[norm][1]: keep[norm]=(f,st,pr)
        if t==3: return None
        eqs=list(keep.values())
        if not eqs:return None
        axes=[i for i in range(3) if any(f[i] for f,_,_ in eqs)]
        i=min(axes,key=lambda j:sum(f[j]>0 for f,_,_ in eqs)*sum(f[j]<0 for f,_,_ in eqs))
        pos=[e for e in eqs if e[0][i]>0]
        negs=[e for e in eqs if e[0][i]<0]
        eqs=[e for e in eqs if not e[0][i]]
        for a,sa,pa in pos:
            for b,sb,pb in negs:
                d=gcd(a[i],b[i])
                r,s=-b[i]//d,a[i]//d
                c=combine(a,r,b,s)
                proof={p:r*v for p,v in pa.items()}
                for p,v in pb.items():proof[p]=proof.get(p,0)+s*v
                eqs.append((c,sa or sb,proof))

def validate(rows,proof):
    # No call to search or to a solver. Only weighted addition.
    acc=(0,0,0,0)
    strict=False
    for i,mult in proof:
        check(type(i)==int and 0<=i<len(rows) and type(mult)==int and mult>0,'bad certificate')
        f,s=rows[i]
        acc=combine(acc,1,f,mult)
        strict |= s
    check(acc[:3]==(0,0,0) and (acc[3]<0 or (acc[3]==0 and strict)),'no contradiction')

def prove(main, supplied=None):
    check(main['mode']=='any' and main['order']==list(range(8)),'expected main problem')
    col,upper,_=evaluate(main['candidate']['expression'])(['true']*8)
    obs=dict(witness(e,main['mode'],main['order']) for e in main['observations'])
    used=set()
    for i,(p,q) in main['evidence'].items():
        check(obs[p]==1 and obs[q]==0 and p^q==1<<int(i),'invalid lower bound')
        used.add(int(i))
    check(upper==len(used)-1,'unmatched bounds')
    prices=[[(*p[1:],0) for p in graph(mask)[2]] for mask in ['ABC','AB','AC','BC']]
    doc={}
    stats=Counter()
    def close(rows,path):
        if supplied is None:
            proof=search(rows)
        else:
            proof=supplied.get(path)
        if proof is None: return False
        validate(rows,proof)
        doc[path]=proof
        stats['contradictions']+=1
        stats['summands']+=len(proof)
        return True
    def zero_output(rows,path,u,rest):
        # For a predicted 0 try to make every restricted maximum >= D+1.
        if close(rows,path):return
        check(rest,'open counterexample to zero prediction: '+path)
        for i,q in enumerate(rest[0]):
            zero_output(rows+[(diff(diff(q,u),UNIT),False)],path+'/'+str(i),u,rest[1:])
    for index,tags in enumerate(product((-1,0,1),repeat=4)):
        path=str(index)
        stats['regions']+=1
        rows=[(diff(Y,X),False),(diff(Z,Y),False)]
        code=0
        for i,(f,tag) in enumerate(zip([E,X,Y,Z],tags)):
            if tag:
                bit=2*i+int(tag<0)
                code|=1<<bit
                rows.append((diff(f if tag>0 else neg(f),UNIT),False))
            else:
                rows.extend([(diff(UNIT,f),True),(diff(UNIT,neg(f)),True)])
        if close(rows,path):
            stats['empty_regions']+=1
            continue
        yes=(col>>code)&1
        for t,u in enumerate(prices[0]):
            name=path+'/'+str(t)
            reduced=rows+[(diff(u,v),False) for v in prices[0] if u!=v]
            if yes:
                if close(reduced,name):continue
                # For a predicted 1, any restricted maximum < D+1 refutes it.
                for r,options in enumerate(prices[1:]):
                    constraints=[(diff(combine(u,1,UNIT,1),v),True) for v in options]
                    check(close(reduced+constraints,name+'/'+str(r)),'open counterexample to one prediction')
            else:
                zero_output(reduced,name,u,prices[1:])
    if supplied is not None: check(set(supplied)==set(doc),'unused proof branches')
    stats['gates']=upper
    stats['essential']=len(used)
    return doc,dict(stats)

def generate(folder):
    main=json.loads((folder/'main.json').read_text(encoding='utf8'))
    doc,stats=prove(main)
    (folder/'linear.json').write_bytes((json.dumps(doc,sort_keys=True,separators=(',',':'))+'\n').encode())
    (folder/'linear_stats.json').write_bytes((json.dumps(stats,sort_keys=True,indent=2)+'\n').encode())
    return stats

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path,nargs='?',default=Path(__file__).resolve().parent/'results')
    p.add_argument('--generate',action='store_true')
    args=p.parse_args()
    if args.generate: generate(args.folder)
    main=json.loads((args.folder/'main.json').read_text(encoding='utf8'))
    proof=json.loads((args.folder/'linear.json').read_text(encoding='utf8'))
    print('Certificate verified',prove(main,proof)[1])
