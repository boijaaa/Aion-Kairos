from base import *
r=np.zeros((4,4),dtype=int)
for w,t,ids,masks in worlds():
    a=np.array([self_moves(m) for m in masks])
    s=list(scores(t,a))
    for i,(v,z) in enumerate(zip(s,s[1:])):
        r[i]+=v.size,(v!=z).sum(),(v!=z).any(0).sum(),(v.min(0)!=z.min(0)).sum()
report('01','from to items changed changed_positions changed_minimum',[[i+1,i+2,*row] for i,row in enumerate(r)])
