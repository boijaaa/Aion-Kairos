from base import *
from hypotheses import safe_masks
from itertools import permutations
data=[(w,t,m) for w,t,ids,ms in worlds() for m in sorted(set(ms))]
u=np.array([[(m&s).bit_count() for s in safe_masks] for w,t,m in data])
t=np.array([t for _,t,_ in data])
rows=[]
for p in permutations([0,*B]):
    a=np.empty_like(u)
    for x in X:
        targets=np.array([x|b for b in p if not x&b])
        a[:,x]=targets[u[:,targets].argmax(1)]
    v=list(scores(t,a))
    rows.append([''.join(map(str,p)),v[0].size,*[(x!=y).sum() for x,y in zip(v,v[1:])]])
report('02','order entries d12 d23 d34 d45',rows)
print('nonzero, largest')
r=np.array([r[2:] for r in rows]);print((r>0).sum(0),r.max(0))
