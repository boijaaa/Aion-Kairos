from model import *
from hypotheses import B, safe_masks
from itertools import permutations
from functools import cache

orders=list(permutations(B))
@cache
def variants(h):
    c=[(s&h).bit_count() for s in safe_masks]
    return np.array([[max([x]+[x|b for b in order if not x&b],key=c.__getitem__) for x in X] for order in orders],dtype=np.uint8)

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
p0,p1,_=np.load('p.npy')
assert np.allclose(pub[0],p1)
assert np.allclose(pub.sum(2),1)
public=abs(pub-p0).sum(2)/2
hidden=abs(pub.mean(0)-p0).sum(1)/2
write(3,'x bits known_mean hidden known_min known_max',([x,x.bit_count(),public[:,x].mean(),hidden[x],public[:,x].min(),public[:,x].max()] for x in X))
np.save('unknown.npy',pub.mean(0))
