import numpy as np
import lab, next, bench
d = np.load("work.npz")
W = d['W']
H,degree = d['H'],d['degree']
env=H,degree,d['obs']
def check(code):
    pred,post=bench.run(code,env,W)
    j=code.choose(pred,d['y'],post)
    print(code.__name__,j, 'loss',np.round(((pred-d['y'][:,None,:])**2).mean((0,2)),5), 'reports',(code.publish(post)>=0).sum(0),flush=True)
    return W[[j]]
def simulate(code, weight, early, probs, n=15):
    rng=np.random.default_rng(755)
    N=len(H)
    counts=np.zeros(4,int)
    for _ in range(n):
        p=np.r_[np.full(48,early), np.ones(72)]
        roots=rng.choice(120,(N,2),p=p/p.sum())
        roots[roots[:,0]==roots[:,1],1]=120
        roots[np.arange(2)[None,:]>=rng.choice(3,(N,1),p=probs)]=120
        signal=H[np.arange(N)[:,None],roots].sum(1)%2
        noise=rng.random((N,3,30,4))<.1
        sim=signal[:,None,:].reshape(N,1,30,4).astype(bool)^noise
        pred,post=bench.run(code,[H,degree,sim],weight)
        pub=code.publish(post)
        hit=((roots//4)==pub).any(1)
        counts += [hit.sum(),(pub>=0).sum()-hit.sum(),(roots[:,0]!=120).sum(),N]
    print(code.__name__,early,probs,'hit wrong nonnull total',counts, flush=True)
if __name__ == '__main__':
    weights=[check(code) for code in [lab,next]]
    for early,probs in [(2.,[.2,.5,.3]),(1.,[.5,.5,0.]),(2.,[.1,.3,.6])]:
        for code,weight in zip([lab,next],weights):
            simulate(code,weight,early,probs)

def prior_diagnostic():
    # Aggregate evidence from y only. Each bin assumes equal weights inside it.
    a,b=np.triu_indices(120,1)
    evidence=[]
    for h,y in zip(H,d['y']):
        patterns=np.concatenate([h[-1:],h[:-1],h[a]!=h[b]]).astype(float)
        evidence.append(9.**(2*(patterns@y)-patterns.sum(-1)))
    likelihood=np.stack(evidence)
    sizes=np.array([1,120,len(a)])
    grouped=np.add.reduceat(likelihood,[0,1,121],axis=1)/sizes
    pi=np.ones(3)/3
    for _ in range(100):
        p=grouped*pi
        pi=(p/p.sum(axis=1,keepdims=True)).mean(axis=0)
    q=likelihood*np.repeat(pi/sizes,sizes)
    q/=q.sum(axis=1,keepdims=True)
    pairs=q[:,121:].sum(axis=0)
    mass=q[:,1:121].sum(axis=0)+np.bincount(a,pairs,minlength=120)+np.bincount(b,pairs,minlength=120)
    print('exploratory zero,one,two',pi,'per claim early and late',mass[:48].mean(),mass[48:].mean())

if __name__ == '__main__':
    prior_diagnostic()
