import numpy as np
import lab, next, bench
d=np.load('work.npz')
for code in (lab,next):
    p,w=bench.run(code,[d[k] for k in ('H','degree','obs')],d['W'])
    j=code.choose(p,d['y'],w)
    print(code.__name__,j,np.round(np.mean((p-d['y'][:,None,:])**2,(0,2)),6),np.sum(code.publish(w)>=0,axis=0))
    u,v=bench.run(code,[d[k] for k in ('H','degree','obs')],d['W'][[j]])
    assert np.allclose(p[:,j],u[:,0]) and np.allclose(w[:,j],v[:,0])
    assert np.array_equal(code.publish(w)[:,j],code.publish(v)[:,0])
# Synthetic check only. The generating process here is an assumption.
rng=np.random.default_rng(9031)
H=np.tile(d['H'],(6,1,1))
degree=np.tile(d['degree'],(6,1))
n=len(H)
i=np.arange(n)
u=rng.choice(next.idx,n)
v=rng.choice(next.idx,n)
while np.any(u//4==v//4):
    mask=u//4==v//4
    v[mask]=rng.choice(next.idx,mask.sum())
k=rng.integers(0,3,n)
u[k==0]=120
v[k<2]=120
truth=H[i,u]!=H[i,v]
noise=rng.random((n,3,30,4))<.10
sim=truth.reshape(n,1,30,4)!=noise
for code,j in [(lab,0),(next,11)]:
    p,w=bench.run(code,[H,degree,sim],d['W'][[j]])
    out=code.publish(w)[:,0]
    print(code.__name__,'simulated',n,'nonzero',sum(k>0),'published',sum(out>=0),'correct',sum((out==u//4)|(out==v//4)))
