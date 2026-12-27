"""Offline permutation analysis. Python 3.10+ and NumPy 2.x. No credentials."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')
import csv, json, math, os
from pathlib import Path
from itertools import combinations
import numpy as np
os.chdir(Path(__file__).resolve().parent)
def rows(name):
    with open(name+'.csv',encoding='utf-8') as f: return list(csv.DictReader(f))
def save(name,records):
    with open(name+'.csv','w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=records[0]); w.writeheader(); w.writerows(records)
repos=json.load(open('repos.json',encoding='utf-8'))
n=len(repos)
base=np.arange(n)
other=np.argsort([x['rank'] for x in repos])
assert [x['id'] for x in repos]==list(base) and sorted(x['rank'] for x in repos)==list(base)
assert list(other)==[0,1,2,4,5,6,3,*range(7,16)]
tags=rows('features')
X=np.array([[int(i in map(int,t['repos'].split())) for t in tags] for i in base])
assert X.shape==(16,16) and X.min()==0 and X.sum(axis=1).min()>0
def graph(edges):
    a=np.zeros((n,n),dtype=int)
    for i,j in edges: assert i!=j; a[i,j]=a[j,i]=1
    return a
ties=graph([(int(r['source']),int(r['target'])) for r in rows('ties')])
links=graph([(r['id'],j) for r in repos for j in r['root_links']])
assert ties.sum()==48 and links.sum()==28
# Integer scaling makes comparison of tied scores exact.
scale=math.lcm(*range(1,17))
def jac(x):
    common=x@x.T
    den=x.sum(axis=1)
    union=den[:,None]+den[None,:]-common
    return common*(scale//union)
U=np.unique(X,axis=1)
assert U.shape[1]==15
scores={'methods':jac(U),'ties':ties,'urls':links,'methods16':jac(X),
        'no_self_tag':jac(np.unique(np.delete(X,6,axis=1),axis=1))}
mods=np.arange(2,16)
def holm(ps):
    p=np.array(ps); idx=p.argsort()
    adj=np.empty_like(p)
    adj[idx]=np.minimum(1,np.maximum.accumulate(p[idx]*np.arange(len(idx),0,-1)))
    return adj
def grouping(ids):
    a,b=np.triu_indices(len(ids),1)
    mask=(b-a)[:,None]%mods[None,:]==0
    return a,b,mask
def test(orders,keys,B,seed,fixed=()):
    ids=next(iter(orders.values()))
    a,b,mask=grouping(ids)
    k=mask.sum(axis=0)
    mask=mask[:,k>0]; k=k[k>0]
    ix=[np.where(col)[0] for col in mask.T]
    # Each sample permutes all labels together. The same sample is reused across m and metrics.
    rng=np.random.default_rng(seed)
    free=np.flatnonzero(~np.isin(ids,fixed))
    samples={key:np.empty((B,len(k)),dtype=np.int32) for key in keys}
    for l in range(0,B,4096):
        r=min(B,l+4096)
        p=np.tile(ids,(r-l,1))
        p[:,free]=rng.permuted(p[:,free],axis=1)
        I=p[:,a]; J=p[:,b]
        for key in keys:
            v=scores[key][I,J]
            for t,idx in enumerate(ix):
                samples[key][l:r,t]=v[:,idx].sum(axis=1)
    out=[]
    for name,order in orders.items():
        assert sorted(order)==sorted(ids)
        sub=[]
        for key in keys:
            unit=scale if key.startswith('method') or key=='no_self_tag' else 1
            v=scores[key][order[a],order[b]]
            obs=v@mask
            sample=samples[key]
            hi=(1+(sample>=obs).sum(axis=0))/(B+1)
            low=(1+(sample<=obs).sum(axis=0))/(B+1)
            q=np.quantile(sample,[.025,.975],axis=0,method='inverted_cdf')
            # Exact random-order mean, allowing fixed anchors.
            val=scores[key]
            fids=ids[free]
            mu=val[np.ix_(fids,fids)][np.triu_indices(len(fids),1)].mean()
            ex=np.array([val[i,j] if i in fixed and j in fixed else
                         val[i,fids].mean() if i in fixed else val[j,fids].mean() if j in fixed else mu
                         for i,j in zip(ids[a],ids[b])])@mask
            av=sample.mean(axis=0)
            assert np.all(abs(av-ex)<7*sample.std(axis=0)/math.sqrt(B)+1e-6)
            for t,mod in enumerate(mods[:len(k)]):
                den=unit*k[t]
                sub.append(dict(order=name,metric=key,mod=mod,pairs=k[t],observed=obs[t]/den,
                    random_exact=ex[t]/den,random_mc=av[t]/den,delta=(obs[t]-ex[t])/den,
                    q025=q[0,t]/den,q975=q[1,t]/den,p_high=hi[t],p_low=low[t],
                    holm14_high=holm(hi)[t],holm_primary_high='',B=B,seed=seed))
        primary=[x for x in sub if x['metric'] in ('methods','ties')]
        for d,z in zip(primary,holm([x['p_high'] for x in primary])): d['holm_primary_high']=z
        out+=sub
    return out
def detail():
    pairs=[]; groups=[]
    for label,order in [('original',base),('first_commit',other)]:
        for i,j in combinations(range(n),2):
            u,v=order[i],order[j]
            pairs.append(dict(order=label,i=i,j=j,id1=u,id2=v,lag=j-i,
                mods=' '.join(str(m) for m in mods if (j-i)%m==0),methods=scores['methods'][u,v]/scale,
                tie=ties[u,v],url=links[u,v],common_tags=' '.join(tags[z]['id'] for z in np.where(X[u]*X[v])[0])))
        for m in mods:
            for residue in range(m):
                members=order[residue::m]
                groups.append(dict(order=label,mod=m,residue=residue,ids=' '.join(map(str,members))))
    save('pairs',pairs);save('groups',groups)
if __name__=='__main__':
    detail()
    main=test({'original':base,'first_commit':other},list(scores),500000,20261227)
    save('results',main)
    save('fixed_pair',test({'fixed_1_15':base},['methods','ties'],200000,20261228,(1,15)))
    drop=[]
    for i in base:
        drop+=test({f'drop_{i}':np.delete(base,i)},['methods','ties'],25000,20261300+int(i))
    save('leave_one_out',drop)
    print('Finished:',len(main),'full results,',len(drop),'leave-one-out results.')
