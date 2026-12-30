import numpy as np

# The 121-vector is the distribution of one randomly selected source.
# Keep joint probabilities as private per-run state to account for XOR.
class Posterior(np.ndarray):
    pass

idx=np.flatnonzero((np.arange(48)%4)<3)
a,b=np.triu_indices(len(idx),1)
mask=idx[a]//4!=idx[b]//4
left,right=idx[a[mask]],idx[b[mask]]
# Keep all singles so unusual sources are still possible.
single=np.full(120,.03/84)
single[idx]=.97/36
prior=np.r_[single*.39,.31,np.full(len(left),.30/len(left))]
project=np.eye(121)[np.r_[np.arange(121),left]]
project[121:]=(project[121:]+np.eye(121)[right])*.5

def predict_joint(w,H):
    """Marginals for a query, allowing two sources to cancel."""
    z=getattr(w,'joint',None)
    if z is None:
        z=np.broadcast_to(prior,(*w.shape[:2],len(prior)))
    p=z[...,:121]@H
    for start in range(0,len(H),24):
        sl=slice(start,start+24)
        pattern=H[sl,left,:]!=H[sl,right,:]
        p[sl]+=z[sl,:,121:]@pattern
    return p

def query(W, degree, count, err, w, H):
    B,J,_=count.shape
    q=predict_joint(w,H).reshape(B,J,30,4)
    p=.1+.8*q
    # Sum of bitwise mutual informations. Ignores within-paper dependence.
    gain=(-p*np.log(p)-(1-p)*np.log1p(-p)+.1*np.log(.1)+.9*np.log(.9)).sum(-1)
    if not hasattr(w,'joint'):
        w=np.broadcast_to(prior@project,w.shape)
    m=np.asarray(w)[...,:120].reshape(B,J,30,4).sum(-1)
    c=np.tanh(W)[None,:,:]
    return (gain + (.06+.10*c[:,:,5,None])*m*(1-m)
            +.015*c[:,:,0,None]*degree[:,None,:]/10
            +.015*c[:,:,1,None]*np.arange(30)/30
            +.03*c[:,:,2,None]*count/3
            +.01*c[:,:,3,None]*err/3
            +.015*c[:,:,4,None]*q.sum(-1))

def update(w,expected,diff):
    joint=getattr(w,'joint',prior)
    pair=expected[:,:,left,:]!=expected[:,:,right,:]
    mismatch=np.concatenate(((expected!=diff[:,:,None,:]).sum(-1),
                             (pair!=diff[:,:,None,:]).sum(-1)),axis=-1)
    z=joint*9.**(-mismatch)
    z/=z.sum(-1,keepdims=True)
    out=(z@project).view(Posterior)
    out.joint=z
    return out

def membership(post):
    m=np.asarray(post)[...,:120].reshape(*post.shape[:2],30,4).sum(-1)
    if hasattr(post,'joint') and post.joint.shape[:2]==post.shape[:2]:
        s=post.joint[...,:120].reshape(*post.shape[:2],30,4).sum(-1)
        return 2*m-s
    return m

def choose(pred,y,post):
    # Retain candidates within a paired standard error of the best Brier.
    # Among these, optimize the expected number of correct reports.
    loss=np.mean((pred-y[:,None,:])**2,axis=-1)
    delta=loss-loss[:,[np.argmin(loss.mean(0))]]
    se=delta.std(0)/np.sqrt(max(1,len(delta)-1))
    keep=delta.mean(0)<=se
    p=membership(post).max(-1)
    value=np.where(p>=.90,p,0).sum(0)
    return int(np.argmax(np.where(keep,value-1.e-6*loss.mean(0),-np.inf)))

def publish(post):
    m=membership(post)
    return np.where(m.max(-1)>=.9,m.argmax(-1),-1)
