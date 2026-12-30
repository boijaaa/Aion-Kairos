import numpy as np

def query(W, degree, count, err, w, H):
    # Broadcast to [cases, candidates, 30].
    B,J,_=count.shape
    mass=w[:,:,:120].reshape(B,J,30,4).sum(-1)
    q=w@H
    F=[np.broadcast_to(degree[:,None,:],count.shape)/10,np.broadcast_to(np.arange(30),count.shape)/30,count/3,err/3,q.reshape(B,J,30,4).sum(-1),mass]
    return sum(x*W[None,:,j,None] for j,x in enumerate(F))

def update(w, expected, diff):
    z=w * 9.**(-np.sum(expected!=diff[:,:,None,:],-1))
    return z/z.sum(-1,keepdims=True)

def choose(pred, y, post):
    loss=((pred-y[:,None,:])**2).mean((0,2))
    return int(loss.argmin())

def publish(post):
    B,J=post.shape[:2]
    mass=post[:,:,:120].reshape(B,J,30,4).sum(-1)
    return np.where(mass.max(-1)>=.9,mass.argmax(-1),-1)
