"""Anonymous, unsupervised mixture of categorical mismatch patterns."""
import numpy as np
from scipy.special import logsumexp
from scipy.cluster.vq import kmeans2

def counts(bits,indices):
    # Global bit orientation is discarded. All named channels are stripped.
    b=bits[:,:,indices]
    pair=b[:,:,1:]^b[:,:,:1]
    key=pair@(1<<np.arange(len(indices)-1))
    n=len(b); d=2**(len(indices)-1)
    return np.bincount((np.arange(n)[:,None]*d+key).ravel(),minlength=n*d).reshape(n,d)

def fit(hist,seed=182):
    # No labels or target number of latent populations.
    n,d=hist.shape
    rng=np.random.default_rng(seed)
    candidates=[]
    for k in range(1,8):
        best=None
        for rep in range(5):
            mu,_=kmeans2(hist.astype(float),k,minit='++',iter=8,seed=rng)
            mu=(mu+.05)/(mu.sum(axis=1,keepdims=True)+.05*d)
            w=np.ones(k)/k
            last=-np.inf
            for _ in range(200):
                z=hist@np.log(mu.T)+np.log(w)
                norm=logsumexp(z,axis=1)
                ll=norm.sum()
                if ll-last<1e-5:break
                last=ll
                p=np.exp(z-norm[:,None])
                w=p.mean(axis=0)
                h=p.T@hist+.05
                mu=h/h.sum(axis=1,keepdims=True)
            if best is None or ll>best[0]:best=(ll,w,mu)
        ll,w,mu=best
        candidates.append(((k*d-1)*np.log(n)-2*ll,w,mu))
    return min(candidates,key=lambda v:v[0]),[float(a) for a,_,_ in candidates]

def assign(model,hist):
    _,w,mu=model
    return np.argmax(hist@np.log(mu.T)+np.log(w),axis=1)
