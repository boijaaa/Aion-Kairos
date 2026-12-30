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

def query(W, degree, count, err, w, H):
    B,J,_=count.shape
    if not hasattr(w,'joint'):
        w=np.broadcast_to(prior@project,w.shape)
    mass=w[:,:,:120].reshape(B,J,30,4).sum(-1)
    q=(w@H).reshape(B,J,30,4)
    uncertainty=(q*(1-q)).sum(-1)
    # Adjust the balance of testing downstream implications versus
    # local confirmation, keeping the supplied variants distinct.
    c=np.tanh(W)
    return (uncertainty+(0.38+.25*c[None,:,5,None])*mass
            +.035*c[None,:,0,None]*degree[:,None,:]/10
            +.025*c[None,:,1,None]*np.arange(30)/30
            +.06*c[None,:,2,None]*count/3
            +.025*c[None,:,3,None]*err/3
            +.05*c[None,:,4,None]*q.sum(-1))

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

def choose(pred,y,post):
    # Use Brier score on the projected predictions returned by the bench.
    return int(np.argmin(np.mean((pred-y[:,None,:])**2,axis=(0,2))))

def publish(post):
    m=np.asarray(post)[...,:120].reshape(*post.shape[:2],30,4).sum(-1)
    if hasattr(post,'joint') and post.joint.shape[:2]==post.shape[:2]:
        s=post.joint[...,:120].reshape(*post.shape[:2],30,4).sum(-1)
        m=2*m-s
        return np.where(m.max(-1)>=.9,m.argmax(-1),-1)
    return np.where(m.max(-1)>=.70,m.argmax(-1),-1)
