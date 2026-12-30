from base import *
rng=np.random.default_rng(404)
rows=[]
t=np.array(T)
for k in range(1000):
    p=[int(rng.choice(u)) for u in UP]
    a=np.broadcast_to(p,t.shape)
    v=list(scores(t,a))
    rows.append([k,v[0].size,*[(x!=y).sum() for x,y in zip(v,v[1:])],'-'.join(map(str,p))])
report('04','draw entries d12 d23 d34 d45 actions',rows)
r=np.array([r[2:6] for r in rows]);print((r>0).sum(0),r.min(0),r.max(0),r.mean(0))
