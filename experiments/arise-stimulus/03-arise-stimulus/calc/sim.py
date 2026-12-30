"""Arise on the attendance worlds. Numpy, no external services."""
import sys,os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[k]='1'
from pathlib import Path
import csv,json,itertools
import numpy as np
from attendance import visit,features
import peer
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base/'arise'))
import policy
folder=base.parent/'logs'
folder.mkdir(exist_ok=True)
def write(name,rows):
    with (folder/name).open('w',encoding='utf-8-sig',newline='') as f:
        wr=csv.DictWriter(f,list(rows[0]));wr.writeheader();wr.writerows(rows)
def save(name,obj):
    (folder/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=lambda x:x.item())+'\n',encoding='utf8')
def hypotheses():
    idx=np.arange(16)
    grid=(np.arange(1,65535)[:,None]>>idx)&1
    mask=np.ones(len(grid),dtype=bool)
    for j in [1,2,4,8]:mask&=(grid<=grid[:,idx|j]).all(1)
    assert mask.sum()==166
    return grid[mask].astype(np.int8)
H=hypotheses()
perms=list(itertools.permutations(range(4)))
W=np.array([[[int(visit(i,[x[j] for j in perm])=='来') for x in features] for perm in perms] for i in range(6)],dtype=np.int8)
assert not set(map(tuple,W[:4].reshape(-1,16)))&set(map(tuple,W[4:].reshape(-1,16)))
def sample(rng,n,train):
    rules=rng.integers(0 if train else 4,4 if train else 6,n)
    perm=rng.integers(0,24,n)
    truth=W[rules,perm]
    order=rng.random((n,16)).argsort(axis=1)
    obs=np.zeros((n,16),dtype=np.int8);np.put_along_axis(obs,order[:,:8],1,axis=1)
    return rules,perm,truth,order,obs
def rank(obs,known,rng):
    # known is -1 where the record is hidden. Never expose unseen outcomes to B.
    assert (known[obs==0]==-1).all()
    weights=(2*known-1)*obs
    matches=(obs*(known==0)).sum(1)[:,None]+weights@H.T
    tie=rng.random(matches.shape)
    ind=np.argpartition(-matches+tie,4,axis=1)[:,:5]
    order=np.take_along_axis(-matches+tie,ind,axis=1).argsort(axis=1)
    top=np.take_along_axis(ind,order,axis=1)
    scores=np.take_along_axis(matches,top,axis=1)
    assert np.all(scores[:,:-1]>=scores[:,1:])
    return top,scores,np.minimum(scores[:,0]-scores[:,1],3)
def fit(rng,families=(0,1,2,3)):
    n=24000
    rules,perm,truth,order,obs=sample(rng,n,True)
    truth=W[np.asarray(families)[rules],perm]
    top,scores,g=rank(obs,np.where(obs,truth,-1),rng)
    action=rng.integers(0,5,n)
    z=np.arange(n)
    test=order[:,8]
    y=(H[top[z,action],test]==truth[z,test]).astype(int)
    counts,raw=peer.properties(H[top]);models={}
    for i in range(4):
        v=g==i
        if v.sum()<400 or min(np.bincount(action[v],minlength=5))<40:
            m=dict(n=int(v.sum()),solo=0,gain=0.,ask=False,proposal=dict(question=None,ranks=[0,0]))
        else:
            m=policy.learn_group(counts[v],raw[v],action[v],y[v])
        models[i]=m
    return models
def alternative(q,ts):
    # Independent implementation of self-computation of A's sticker.
    touched=set()
    positions=(q[1:3] if q[0]=='diff' else [q[1]])
    values={}
    for j in positions:
        for p in range(16):
            if any(int(ts[j,p])!=int(ts[j,p^(1<<i)]) for i in range(4)):touched.add((j,p))
        values[j]=sum((j,p) in touched for p in range(16))
    if q[0]=='count':return values[q[1]]>=q[2]
    if q[0]=='diff':return values[q[1]]-values[q[2]]>=q[3]
    return (q[1],q[2]) in touched
def act(model,g,top,rng):
    n=len(g);a=np.arange(n)
    policies={s:np.zeros(n,dtype=int) for s in ('first','solo','main','free','shuffle','forced','reverse','self')}
    flags={s:np.zeros(n,dtype=int) for s in policies}
    branch=np.full(n,-1,dtype=int)
    for j,m in model.items():
        v=a[g==j];b=m['solo'];p=m['proposal'];q=p['question']
        for mode in policies:
            if mode!='first':policies[mode][v]=b
        if not len(v) or q is None:continue
        # Primary trigger comes directly from Arise; auxiliary and forced are counterfactual replays.
        decision={mode:(m['ask'] if mode in ('main','self','shuffle','reverse') else m['gain']>0 if mode=='free' else mode=='forced') for mode in policies}
        tables=H[top[v]]
        reply=peer.answer(tables,q)
        local=np.array([alternative(q,t) for t in tables])
        assert np.array_equal(reply,local)
        branch[v]=reply.astype(int)
        shuffled=rng.permutation(reply)
        for mode in policies:
            if not decision[mode]:continue
            bits={'shuffle':shuffled,'self':local,'reverse':~reply}.get(mode,reply)
            flags[mode][v]=1
            policies[mode][v]=np.take(np.array(p['ranks']),bits.astype(int))
    assert np.array_equal(policies['self'],policies['main'])
    return policies,flags,branch
def one(seed):
    rng=np.random.default_rng(seed)
    model=fit(rng)
    n=4800
    rules,perm,truth,order,obs=sample(rng,n,False)
    top,scores,g=rank(obs,np.where(obs,truth,-1),rng)
    policies,flags,branch=act(model,g,top,rng)
    # Scoring happens only after decisions are final.
    pred={s:H[top[np.arange(n),inds]] for s,inds in policies.items()}
    hit={s:(v==truth)&(obs==0) for s,v in pred.items()}
    ref=hit['solo'];rows=[]
    for mode,h in hit.items():
        fixed=(~ref)&h;broken=ref&(~h)
        rows.append(dict(seed=seed,mode=mode,n=n,asked=int(flags[mode].sum()),changed=int((policies[mode]!=policies['solo']).sum()),tests=8*n,correct=int(h.sum()),fix=int(fixed.sum()),broken=int(broken.sum()),net=int(fixed.sum()-broken.sum()),perfect=int((h.sum(1)==8).sum())))
    if seed==7310:
        detail=[]
        for i in range(n):
            line=dict(index=i,rule=int(rules[i])+1,perm=int(perm[i]),seen=' '.join(map(str,order[i,:8])),candidates=' '.join(map(str,top[i])),scores=' '.join(map(str,scores[i])),group=g[i],reply_if_asked=branch[i])
            for mode in policies:
                line[mode+'_ask']=flags[mode][i]
                line[mode+'_rank']=int(policies[mode][i])+1
                line[mode+'_hits']=hit[mode][i].sum()
            detail.append(line)
        write('first_seed.csv',detail)
    return model,rows
def main():
    logs=[];models={}
    for seed in range(7310,7320):
        models[seed],data=one(seed)
        logs+=data
        print(seed,[(r['mode'],r['asked'],r['net']) for r in data if r['mode'] in ['main','free','forced']],flush=True)
    save('models.json',models);write('runs.csv',logs)
    rows=[]
    for m in dict.fromkeys(r['mode'] for r in logs):
        g=[r for r in logs if r['mode']==m]
        rows.append(dict(mode=m,**{k:sum(r[k] for r in g) for k in ('n','asked','changed','tests','correct','fix','broken','net','perfect')},win=sum(r['net']>0 for r in g),tie=sum(r['net']==0 for r in g),loss=sum(r['net']<0 for r in g)))
    write('summary.csv',rows)
    for r in rows:print(r)
if __name__=='__main__':main()
