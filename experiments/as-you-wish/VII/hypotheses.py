"""Generate hypothetical policies from the rules of the public game and the bird's own prior response."""
from itertools import combinations,permutations
from functools import cache
from collections import Counter
from pathlib import Path
import numpy as np
from circuit import R
ROOT=Path(__file__).resolve().parent
T=list(dict.fromkeys(r[:16] for r in R))
C=Counter(T.index(r[:16]) for r in R)
X=range(16)
B=(8,4,2,1)
UP=[[x]+[x|b for b in B if not x&b] for x in X]
DN=[[x]+[x^b for b in B if x&b] for x in X]
SAFE=np.array([[min(t[z] for z in DN[y]) for y in X] for t in T],dtype=int)
def canonical(t):
    return min(tuple(t[sum(a for a,b in zip(P,B) if x&b)] for x in X) for P in permutations(B))
families=[canonical(t) for t in T]
F=[sorted(set(families)).index(a) for a in families]
assert len(set(F))==13

def legal(t):
    pairs=[(p,q) for p in X if t[p] for q in X if not t[q] and
           (p^q).bit_count()==2 and p.bit_count()==q.bit_count()]
    if not pairs:
        pairs=[(p,q) for p in X if t[p] for q in X if not t[q] and (p^q).bit_count()==1]
    return [pair+rest for pair in pairs for rest in combinations([i for i in X if i not in pair],3)]
KEYS=sorted({k for t in T for k in legal(t)})
INDEX={k:i for i,k in enumerate(KEYS)}
LEGAL=[[INDEX[k] for k in legal(t)] for t in T]
SET=[set(a) for a in LEGAL]
ONES=[sum(t[i]<<w for w,t in enumerate(T)) for i in X]
@cache
def split(h):
    return [abs(h.bit_count()-2*(s&h).bit_count()) for s in ONES]
def prior_self(t,key):
    p,q,*pool=key
    h=ONES[p]&~ONES[q]
    for _ in range(2):
        j=min(pool,key=split(h).__getitem__)
        pool.remove(j)
        h&=ONES[j] if t[j] else ~ONES[j]
    return h
safe_masks=[sum(int(a)<<i for i,a in enumerate(col)) for col in SAFE.T]
@cache
def self_moves(h):
    c=[(s&h).bit_count() for s in safe_masks]
    return [max(u,key=c.__getitem__) for u in UP]

def choices(w):
    ids=np.array(LEGAL[w],dtype=np.int32)
    t=T[w]
    K=np.array([KEYS[i] for i in ids])
    h=[prior_self(t,KEYS[i]) for i in ids]
    actions=np.array([self_moves(a) for a in h])
    def across(x):return np.broadcast_to(x[:,None],actions.shape)
    def dist(a,b):return np.vectorize(int.bit_count,otypes=[int])(np.asarray(a^b,dtype=object))
    init=np.arange(16)[None,:]
    fields={'order':np.zeros_like(actions),'number':across(K.sum(1)),
            'density':across(np.array([int(x).bit_count() for x in K.ravel()]).reshape(K.shape).sum(1)),
            'distance':sum(dist(K[:,i:i+1],init) for i in range(5)),
            'remaining':across(np.array([a.bit_count() for a in h])),
            'change':(actions!=init).astype(int),
            'immediate':np.array(t)[actions],
            'responses':np.array([sum(t[z] for z in DN[y]) for y in X])[actions]}
    # Enumerate both best and worst response trajectories at every legal horizon.
    for op,fn in [('min',np.minimum),('max',np.maximum)]:
        v=np.broadcast_to(np.array(t),actions.shape)
        for r in range(1,6):
            by_move=np.column_stack([fn.reduce(v[:,d],axis=1) for d in DN])
            v=np.take_along_axis(by_move,actions,axis=1)
            fields[op+str(r)]=v
    out={}
    for name,v in fields.items():
        for sign in (1,-1):
            if name=='order' and sign<0:continue
            a=v*sign
            for tie in ['first','last']:
                best=a.argmax(0) if tie=='first' else len(a)-1-a[::-1].argmax(0)
                out[(name,'up' if sign>0 else 'down',tie)]=ids[best]
    return out

def generate():
    batches=[choices(w) for w in range(len(T))]
    names=list(batches[0])
    return names,np.array([[d[k] for d in batches] for k in names])
if __name__=='__main__':
    names,A=generate()
    print(A.shape,'distinct',len(set(a.tobytes() for a in A)))
    k=names.index(('min5','down','first'))
    print([names[i] for i,a in enumerate(A) if np.array_equal(a,A[k])])
