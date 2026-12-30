import numpy as np

# Early origins are common, but reserve some probability for later ones.
_prior=np.r_[np.full(48,.72/48),np.full(72,.05/72),.23]
_bits=(np.arange(16)[:,None]>>np.arange(4))&1
_dist=(_bits[:,None,:]!=_bits[None,:,:]).sum(-1)
_noise=.1**_dist*.9**(4-_dist)

def _init(w):
    start=(w[...,120:]==.5)&(w[...,0:1]==w[...,119:120])&(w[...,0:1]==np.float32(1/240))
    return np.where(start,_prior,w)

def query(W,degree,count,err,w,H):
    B,J,_=count.shape
    p=_init(w)
    # Entropy of the observed 4-bit word, accounting for dependence.
    code=(H.reshape(B,121,30,4)@np.array([1,2,4,8],np.float32)).astype(int)
    prob=(p@_noise[code].reshape(B,121,-1)).reshape(B,J,30,16)
    info=-(prob*np.log(prob)).sum(-1)-1.3003318935657929
    mass=p[:,:,:120].reshape(B,J,30,4).sum(-1)
    q=(p@H).reshape(B,J,30,4).sum(-1)
    F=[degree[:,None,:]/10,np.arange(30)/30,count/3,err/3,q,mass]
    bias=sum(x*np.tanh(W[None,:,j,None]) for j,x in enumerate(F))
    return info*(1+.06*bias)+.025*mass

def update(w,expected,diff):
    z=_init(w)*9.**(-np.sum(expected!=diff[:,:,None,:],-1))
    return z/z.sum(-1,keepdims=True)

def choose(pred,y,post):
    # Evaluate the proposed source against independent measurements.
    m=post[:,:,:120].reshape(*post.shape[:2],30,4).sum(-1)
    pick=m.argmax(-1)
    hit=np.take_along_axis(y.reshape(len(y),1,30,4),pick[:,:,None,None],axis=2)[:,:,0,:]
    cond=np.take_along_axis(post[:,:,:120].reshape(*post.shape[:2],30,4),pick[:,:,None,None],axis=2)[:,:,0,:]
    v=(cond*hit).sum(-1)/np.maximum(cond.sum(-1),1e-30)
    score=np.mean((m.max(-1)>=.8)*(v-.5),axis=0)
    return int(np.argmax(score-10*((pred-y[:,None,:])**2).mean((0,2))))

def publish(post):
    mass=post[:,:,:120].reshape(*post.shape[:2],30,4).sum(-1)
    return np.where(mass.max(-1)>=.8,mass.argmax(-1),-1)
