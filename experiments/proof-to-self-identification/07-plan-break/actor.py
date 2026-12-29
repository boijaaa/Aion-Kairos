"""The only new decision-maker. No environment imports or physical labels."""
import numpy as np

class Actor:
    def __init__(self,decoder,eta):
        # Start both stages with the same earlier two-input policy.
        self.decoder=int(decoder)
        table=np.array([(self.decoder>>v)&1 for v in range(4)])
        self.w=np.broadcast_to(6.*table-3.,(81,8,4)).copy()
        self.baseline=np.full(81,33.)
        self.eta=eta

    def plan(self,stimulus):
        return ((self.decoder>>stimulus)&1).astype(np.uint8)

    def act(self,stimulus,s0,s1,coins=None):
        # Literal outputs. All categorical score pairs use the same update.
        state=9*s0+s1
        ix=state[:,None]*32+4*np.arange(8)+stimulus
        logit=self.w.ravel()[ix]
        if coins is None:return (logit>0).astype(np.uint8)
        p=1./(1.+np.exp(-logit))
        a=(coins<p).astype(np.uint8)
        self.cache=state,ix,a,p
        return a

    def update(self,total_failures):
        state,ix,a,p=self.cache
        advantage=self.baseline[state]-total_failures.astype(float)
        delta=np.bincount(ix.ravel(),weights=((a-p)*advantage[:,None]).ravel(),minlength=self.w.size)
        n=np.maximum(np.bincount(state,minlength=81),128)
        self.w+=self.eta*delta.reshape(self.w.shape)/n[:,None,None]
        np.clip(self.w,-8,8,out=self.w)
        self.baseline-=.3*np.bincount(state,weights=advantage,minlength=81)/n
