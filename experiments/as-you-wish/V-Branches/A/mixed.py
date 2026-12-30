from model import *
from hypotheses import B, safe_masks
from itertools import permutations
from functools import cache
orders=list(permutations(B))
@cache
def variants(h):
    c=[(s&h).bit_count() for s in safe_masks]
    return np.array([[max([x]+[x|b for b in order if not x&b],key=c.__getitem__) for x in X] for order in orders],dtype=np.uint8)

def mixed(w):
    ids=LEGAL[w]
    hs=np.array([prior_self(T[w],KEYS[k]) for k in ids],dtype=object)
    unique,inverse=np.unique(hs,return_inverse=True)
    a=np.stack([variants(h) for h in unique],1).reshape(-1,16)
    v=np.broadcast_to(np.array(T[w],dtype=np.uint8),a.shape)
    for _ in range(5):
        v=np.take_along_axis(np.column_stack([v[:,d].min(1) for d in DN]),a,1)
    v=v.reshape(len(orders),-1,16)[:,inverse,:]
    m=(v==v.max(1,keepdims=True))
    return (m/m.sum(1,keepdims=True)).mean(0).T

def grouped(score,reps,rng):
    out=np.zeros((2,2,reps))
    two=np.array([x for x in X if x.bit_count()==2])
    for w,ids in enumerate(LEGAL):
        help_prob=mixed(w)
        states=rng.choice(two,(reps,16))
        for x in X:
            val=score[x,ids]
            if np.all(val==0):continue
            ii=np.where(states==x)[0]
            for teacher in range(2):
                if teacher==1:
                    cdf=help_prob[x].cumsum()
                    cdf[-1]=1
                    ix=cdf.searchsorted(rng.random(reps+len(ii)),side='right')
                else:
                    ix=rng.integers(len(ids),size=reps+len(ii))
                out[0,teacher]+=val[ix[:reps]]
                np.add.at(out[1,teacher],ii,val[ix[reps:]])
    return out

def get_score():
    p=np.load('p.npy')[0]
    q=np.load('unknown.npy')
    with np.errstate(divide='ignore'):
        score=np.log(q/p)
    score[abs(score)<1e-12]=0
    return score

def per_order():
    pub=np.zeros((len(orders),16,len(KEYS)))
    for w,ids in enumerate(LEGAL):
        hs=np.array([prior_self(T[w],KEYS[k]) for k in ids],dtype=object)
        unique,inverse=np.unique(hs,return_inverse=True)
        a=np.stack([variants(h) for h in unique],1).reshape(-1,16)
        v=np.broadcast_to(np.array(T[w],dtype=np.uint8),a.shape)
        for _ in range(5):
            v=np.take_along_axis(np.column_stack([v[:,d].min(1) for d in DN]),a,1)
        v=v.reshape(len(orders),-1,16)[:,inverse,:]
        m=(v==v.max(1,keepdims=True))
        pub[:,:,ids]+=(m/m.sum(1,keepdims=True)).transpose(0,2,1)/len(T)
    return pub
