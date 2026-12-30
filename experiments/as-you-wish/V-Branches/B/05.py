from base import *
from hypotheses import safe_masks
data=[(w,t,m) for w,t,ids,ms in worlds() for m in sorted(set(ms))]
u=np.array([[(m&s).bit_count() for s in safe_masks] for w,t,m in data])
t=np.array([t for _,t,_ in data])
a=np.array([self_moves(m) for w,_,m in data])
r=np.zeros((69,4),dtype=int)
for x in X:
    for y in UP[x]:
        valid=np.flatnonzero(a[:,x]!=y)
        if not len(valid):continue
        loss=u[valid,a[valid,x]]-u[valid,y]
        b=a[valid].copy();b[:,x]=y
        v=list(scores(t[valid],b))
        np.add.at(r[:,0],loss,1)
        for j in (1,2,3):
            np.add.at(r[:,j],loss,(v[j]!=v[j+1]).any(1))
report('05','lost variants any23 any34 any45',[[i,*row] for i,row in enumerate(r) if row[0]])
print(r.sum(0))
