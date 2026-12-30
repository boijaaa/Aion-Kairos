"""Outcome simulator. Equivalence of the acceleration with the original ranking is audited."""
import os,sys
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[k]='1'
from pathlib import Path
import numpy as np
from itertools import combinations,permutations
from functools import lru_cache
from attendance import features,visit
import peer
from worlds import novel
import methods as learn
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P/'arise'))
from policy import questions
def grid():
    idx=np.arange(16)
    grid=(np.arange(1,65535)[:,None]>>idx)&1
    mask=np.ones(len(grid),dtype=bool)
    for j in [1,2,4,8]:mask&=(grid<=grid[:,idx|j]).all(1)
    assert mask.sum()==166
    return grid[mask].astype(np.int8)
H=grid()
C,F=peer.properties(H[:,None,:].repeat(5,axis=1))
C=C[:,0];F=F[:,0]
QUEST=[t for t,_ in questions(np.zeros((1,5)),np.zeros((1,5,16)))]
assert len(QUEST)==480
CODE=np.array([([0,t[1],0,t[2]] if t[0]=='count' else [1,*t[1:]] if t[0]=='diff' else [2,t[1],0,t[2]]) for t in QUEST]+[[3,0,0,0]])
Q=learn.Q;NONE=learn.NONE
def obtain(top,physical):
    # Pure function of 5 proposed tables and the single requested ID. Silence has bit 0.
    y=np.zeros(len(top),dtype=np.int64)
    kind,i,j,t=CODE[physical].T
    a=np.arange(len(top))
    for k in (0,1,2):
        z=a[kind==k]
        if len(z)==0:continue
        L=top[z,i[z]]
        if k==0:y[z]=C[L]>=t[z]
        elif k==1:y[z]=(C[L]-C[top[z,j[z]]])>=t[z]
        else:y[z]=F[L,t[z]]
    return y
bits=(1<<np.arange(16))
HM=(H@bits).astype(np.uint16)
masks=np.array([sum(1<<j for j in c) for c in combinations(range(16),8)],dtype=np.uint16)
unseen=np.array([np.where(m&bits==0)[0] for m in masks],dtype=np.uint8)
assert len(masks)==12870
PMS=np.array([[features.index(tuple(x[j] for j in p)) for x in features] for p in permutations(range(4))])
rules={str(i+1):[int(visit(i,x)=='来') for x in features] for i in range(6)}
rules.update(novel())
IDS=list(rules)
World=np.array([np.asarray(rules[k])[PMS] for k in IDS],dtype=np.int8)
W=(World@bits).astype(np.uint16)
assert sum(len(set(a)) for a in W)==len(set(W.ravel()))==166
assert set(W.ravel())==set(HM)
# Build index using only the observation mask and observed positives.
def init_cache():
    # Cache all attainable partial observations once. Each row contains the
    # sorted 166 ranks before tie breaking. Unobserved labels are not keys.
    out=P/'_cache';out.mkdir(exist_ok=True)
    required=['index','order','bins']
    if all((out/(f+'.npy')).exists() for f in required):return
    lookup=np.zeros((len(masks),256),np.int32)-1
    all_orders=[];all_bins=[];base=0
    for lo in range(0,len(masks),128):
        M=masks[lo:lo+128]
        positive=M[:,None]&HM[None,:]
        pos=(np.arange(16)[None,:]+np.zeros((len(M),1),int))[(M[:,None]&bits)!=0].reshape(-1,8)
        comp=np.zeros(positive.shape,np.uint16)
        for j in range(8):comp|=((positive>>pos[:,j,None])&1).astype(np.uint16)<<j
        keys,sample=np.unique(comp.ravel()+np.repeat(np.arange(len(M))*256,len(HM)),return_index=True)
        u=keys//256;v=keys%256
        lookup[u+lo,v]=base+np.arange(len(keys));base+=len(keys)
        # Compute visible mismatch scores only.
        err=np.bitwise_count(positive.ravel()[sample,None]^positive[u])
        ords=np.argsort(err,axis=1,kind='stable').astype(np.uint8)
        counts=np.array([(err==j).sum(axis=1) for j in range(5)]).T
        assert (counts.sum(1)>=5).all()
        all_orders.append(ords);all_bins.append(counts.cumsum(axis=1).astype(np.uint8))
    for k,v in zip(required,[lookup,np.vstack(all_orders),np.vstack(all_bins)]):
        np.save(out/(k+'.npy'),v)
@lru_cache(None)
def cache():
    return [np.load(P/'_cache'/(k+'.npy'),mmap_mode='r') for k in ('index','order','bins')]
visible=np.array([np.where(m&bits!=0)[0] for m in masks],dtype=np.uint8)
def rank(rng,im,observed):
    lookup,order,bins=cache()
    assert not np.any(observed&~masks[im])
    encoded=np.zeros(len(im),np.uint16)
    for i in range(8):encoded|=((observed>>visible[im,i])&1)<<i
    key=lookup[im,encoded];assert key.min()>=0
    cum=bins[key].astype(np.int64)
    s=np.minimum(cum[:,0],5)-1
    assert s.min()>=0
    # Uniform sampling without replacement within ties.
    used=np.empty((len(im),5),np.int64)
    draws=np.empty_like(used)
    for j in range(5):
        limit=cum[:,0].copy()
        for z in range(1,j+1):limit=np.where(limit<=j,cum[:,z],limit)
        pick=(rng.random(len(im))*(limit-j)).astype(np.int64)
        for k in range(j):
            pick+=pick>=used[:,k]
        draws[:,j]=pick
        if j==4:break
        used[:,j]=pick
        used[:,:j+1].sort(axis=1)
    return s,order[key[:,None],draws]
class Batch:
    def __init__(self,rng,ids,n,balanced=False):
        chosen=np.repeat(ids,n//len(ids)) if balanced else rng.choice(ids,size=n)
        self.kind=chosen
        self.perm=rng.integers(24,size=n)
        self.truth=W[chosen,self.perm]
        im=rng.integers(len(masks),size=n)
        self.im=im
        self.mask=masks[im]
        self.s,self.top=rank(rng,im,self.mask&self.truth)
        self.probe=1<<unseen[im,rng.integers(8,size=n)].astype(np.int64)
    def reward(self,chosen):
        got=HM[self.top[np.arange(len(chosen)),chosen]]
        return ((got^self.truth)&self.probe==0).astype(np.int8)
    def wrong(self,chosen):
        got=HM[self.top[np.arange(len(chosen)),chosen]]
        return (got^self.truth)&~self.mask
