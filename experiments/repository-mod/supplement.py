"""Exploratory locality test + exact conditional mod 7 cross-check."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')
import numpy as np
from run import base,other,ties,scores,scale,save,holm,rows
from itertools import combinations
from functools import lru_cache
from collections import Counter

# Independent grouping by residue instead of pair distance. Verify 14 x 2 x 5 scores.
for r in rows('results'):
    seq=base if r['order']=='original' else other
    m=int(r['mod']); metric=r['metric']
    pairs=[pair for offset in range(m) for pair in combinations(seq[offset::m],2)]
    u=1 if metric in ('ties','urls') else scale
    got=sum(scores[metric][i,j] for i,j in pairs)/(len(pairs)*u)
    assert len(pairs)==int(r['pairs']) and abs(got-float(r['observed']))<1e-12

# For m=7 and IDs 1 & 15 fixed, choose the third member of their triple,
# then the other triple; enumerate all unordered matchings of the final 10.
@lru_cache(None)
def match(t):
    if not t: return Counter({0:1})
    c=Counter()
    for k in range(1,len(t)):
        for h,num in match(t[1:k]+t[k+1:]).items():
            c[h+ties[t[0],t[k]]]+=num
    return c

def exact():
    hist=Counter()
    rest=set(range(16))-{1,15}
    for x in rest:
        left=rest-{x}
        for b in combinations(sorted(left),3):
            s=sum(ties[i,j] for tri in [(1,15,x),b] for i,j in combinations(tri,2))
            for k,count in match(tuple(sorted(left-set(b)))).items():
                hist[s+k]+=count
    N=sum(hist.values()); assert N==14*286*945
    save('exact7',[dict(tie_count=h,allocations=hist[h],prob=hist[h]/N) for h in sorted(hist)])
    p=sum(v for h,v in hist.items() if h>=3)/N
    print('Conditional mod 7:',N,p,sum(h*v for h,v in hist.items())/N)
    obs=next(r for r in rows('fixed_pair') if r['metric']=='ties' and r['mod']=='7')
    assert abs(p-float(obs['p_high']))<.005

def locality():
    B=500000; seed=20261229
    rng=np.random.default_rng(seed)
    a,b=np.triu_indices(16,1)
    near=b-a==1
    # An integer multiple of centered negative index distance, for exact ties.
    w=17-3*(b-a)
    assert w.sum()==0
    data=[]
    for key in ['methods','ties']:
        val=scores[key]; unit=scale if key=='methods' else 1
        den=np.linalg.norm(w)*np.linalg.norm(val[a,b]-val[a,b].mean())
        dist=np.empty((2,B),dtype=np.int64)
        for l in range(0,B,4096):
            r=min(B,l+4096)
            order=rng.permuted(np.tile(base,(r-l,1)),axis=1)
            v=val[order[:,a],order[:,b]]
            dist[0,l:r]=v[:,near].sum(axis=1)
            dist[1,l:r]=v@w
        for label,order in [('original',base),('first_commit',other)]:
            x=val[order[a],order[b]]
            for t,(kind,num,norm) in enumerate([('adjacent',x[near].sum(),15*unit),('corr_with_negative_lag',x@w,den)]):
                data.append(dict(order=label,metric=key,stat=kind,observed=num/norm,random_mean=dist[t].mean()/norm,
                     p_high=(1+(dist[t]>=num).sum())/(B+1),B=B,seed=seed))
    for d,z in zip(data,holm([d['p_high'] for d in data])): d['holm8_high']=z
    save('locality',data)
if __name__=='__main__':
    exact()
    locality()

def families():
    # Sensitivity to treating related repositories as multiple observations.
    B=100000; rng=np.random.default_rng(20261230)
    d=[]
    for excluded in [(8,9),(3,4,5,6,9)]:
        for order,raw in [('original',base),('first_commit',other)]:
            kept=raw[~np.isin(raw,excluded)]
            a,b=np.triu_indices(len(kept),1)
            w=len(kept)+1-3*(b-a)
            val=scores['methods']
            x=val[kept[a],kept[b]]; obs=x@w
            dist=[]
            for l in range(0,B,4096):
                p=rng.permuted(np.tile(kept,(min(B-l,4096),1)),axis=1)
                dist.append(val[p[:,a],p[:,b]]@w)
            perm=np.concatenate(dist)
            d.append(dict(excluded=' '.join(map(str,excluded)),order=order,n=len(kept),
                correlation=np.corrcoef(x,w)[0,1],p_high=(1+(perm>=obs).sum())/(B+1),B=B,seed=20261230))
    save('families',d)
if __name__=='__main__': families()
