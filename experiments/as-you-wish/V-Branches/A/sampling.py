from model import *
def llr_samples(p,q,states,n,reps,rng):
    # The joint draw of x and its public dossier is equivalent to independent world draws.
    a=p[states].reshape(-1)/len(states)
    b=q[states].reshape(-1)/len(states)
    assert a.min()>0
    with np.errstate(divide='ignore'):
        value=np.log(b/a)
    value[abs(value)<1e-12]=0
    out=np.empty((2,reps))
    for j,m in enumerate((a,b)):
        # Collapse identical log ratios before drawing.
        distinct,idx=np.unique(value,return_inverse=True)
        weight=np.bincount(idx,weights=m)
        cdf=np.cumsum(weight)
        cdf[-1]=1
        for start in range(0,reps,100):
            nth=min(reps-start,100)
            ids=np.searchsorted(cdf,rng.random((nth,n)),side='right')
            out[j,start:start+nth]=distinct[ids].sum(1)
    return out
