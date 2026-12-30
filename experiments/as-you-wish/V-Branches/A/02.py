from model import *
from hypotheses import ONES, split, safe_masks, UP, self_moves
from functools import cache
from itertools import product

def probe(t,k,rev):
    p,q,*pool=KEYS[k]
    if rev:pool.reverse()
    h=ONES[p]&~ONES[q]
    for _ in range(2):
        j=min(pool,key=split(h).__getitem__)
        pool.remove(j)
        h&=ONES[j] if t[j] else ~ONES[j]
    return h

@cache
def move(h,rev):
    c=[(s&h).bit_count() for s in safe_masks]
    return [max(([u[0]]+u[:0:-1]) if rev else u,key=c.__getitem__) for u in UP]

p0,p1,_=np.load('p.npy')
rows=[]
for test,goal in product([0,1],repeat=2):
    pub=np.zeros_like(p1)
    for w,ids in enumerate(LEGAL):
        a=np.array([move(probe(T[w],k,test),goal) for k in ids])
        v=np.broadcast_to(T[w],a.shape)
        for _ in range(5):
            v=np.take_along_axis(np.column_stack([v[:,d].min(1) for d in DN]),a,1)
        m=(v==v.max(0))
        pub[:,ids]+=(m/m.sum(0)).T/len(T)
    if test==goal==0: assert np.allclose(pub,p1)
    for x in X:
        rows.append((test,goal,x,abs(pub[x]-p0[x]).sum()/2))
write(2,'reverse_tests reverse_moves x random_help',rows)
