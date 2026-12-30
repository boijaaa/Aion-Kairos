from base import *
from hypotheses import safe_masks
data=[(w,t,m) for w,t,ids,ms in worlds() for m in sorted(set(ms))]
u=np.array([[(m&s).bit_count() for s in safe_masks] for w,t,m in data])
t=np.array([t for _,t,_ in data])
rng=np.random.default_rng(303)
rows=[]
for k in range(120):
    a=np.empty_like(u)
    for x in X:
        targets=rng.permutation(UP[x])
        a[:,x]=targets[u[:,targets].argmax(1)]
    v=list(scores(t,a))
    rows.append([k,v[0].size,*[(x!=y).sum() for x,y in zip(v,v[1:])]])
report('03','draw entries d12 d23 d34 d45',rows)
r=np.array([r[2:] for r in rows]);print((r>0).sum(0),r.min(0),r.max(0),r.mean(0))
