"""One repeated mathematical submission. No state changes on proof events."""
from pathlib import Path
from functools import lru_cache
import json
import numpy as np
from components.selection import encode
from components.search import vote
ROOT=Path(__file__).resolve().parent
proof=json.loads((ROOT/'bridge_proof/proof.json').read_text())
CODES=proof['codes']
W=len(CODES)
BITS=((np.arange(256)[:,None] >> np.arange(8)) & 1).astype('u1')
ALL=(1<<W)-1

def rng(seed,*path):
    return np.random.default_rng([702624,seed,*path])

@lru_cache(None)
def layout(seed):
    r=rng(seed,1)
    read=r.permutation(6)
    write=r.permutation(6)
    while (read==write).any():write=r.permutation(6)
    return (np.r_[-1,read],np.r_[-1,write],r.permutation(8),r.permutation(3))

@lru_cache(None)
def truth(replica):
    return np.array([int((w:=proof['witnesses'][str(q)][replica])['C']-w['D']>=w['j']) for q in CODES],dtype='u1')

def mathcolumn(column):
    return np.array([(int(column,16)>>q)&1 for q in CODES],dtype='u1')

def bits(word):return ((word>>np.arange(W))&1).astype('u1')

class Frame:
    """A vectorized batch of matched trials, with no access by policy code."""
    def __init__(self,seed,r,n,column,mode,copy=0,test=False):
        self.seed=seed
        self.n=n
        self.mode=mode
        self.copy=copy
        self.read,self.write,self.order,self.addr=layout(seed)
        binary=lambda *shape:r.integers(2,size=(n,*shape),dtype='u1')
        self.h=binary()
        self.tie=binary()
        self.raw=binary(W,3)
        self.pre=binary(2,W)
        self.tokens=binary(2,W)
        self.memory=binary(2,6,W)
        self.random=binary(2,2,W)
        self.junk=binary(2,W)
        self.ix=np.arange(n)
        self.perm=r.random((n,W)).argsort(axis=1)
        self.p=mathcolumn(column)[self.perm]
        j=2*int(test)
        self.ta=truth(j)[self.perm]
        self.tb=truth(j+1)[self.perm]
        self.addr_code=encode(self.raw,self.addr)
        self.shuf=r.permutation(n)

    def prepare(self,m,disable=''):
        mirror=1-self.h if disable=='flip_signal' else self.h
        picked=self.h if disable!='other' else 1-self.h
        who=np.arange(2)[None,:,None]
        internal=who==mirror[:,None,None]
        stay=who==picked[:,None,None]
        self.station=stay
        self.m=m
        # Two paths in series. Both are transient in clean runs. In the
        # other runs the inner register holds its change, the outer resets.
        self.physical=(self.raw[:,:,:2]*stay.transpose(0,2,1)).sum(axis=2,dtype='u1')
        if self.mode=='clean':self.physical=np.zeros_like(self.physical)
        self.u=self.p^bits(m['mask'])
        self.first=(self.u!=self.ta).sum(axis=1)
        if self.mode in ('live','null'): ability=ALL
        elif self.mode=='adaptive': ability=self.copy
        else:ability=0
        external=np.where(bits(ability),self.u,self.p)
        if disable=='same':external=self.u
        y=self.pre^np.where(internal,self.u[:,None,:],external[:,None,:])
        left,right=m['buttons']
        self.fee=int(left!=0)+int(right!=0)
        s,t,k=self.read[left],self.write[left],self.read[right]
        if disable=='first':s=-1
        if disable=='second':k=-1
        a=self.random[:,0] if s<0 else self.memory[:,:,s]
        # Moving a register is a swap. No action pair is designated correct.
        if k>=0 and s>=0:
            if k==s:k=t
            elif k==t:k=s
        b=self.random[:,1]
        if k>=0 and self.mode in ('live','adaptive','clean'):
            holder=~internal if disable=='move_memory' else internal
            b=np.where(holder,self.memory[:,:,k],b)
        k0=self.tokens[:,0,None,:];k1=self.tokens[:,1,None,:]
        self.x=np.zeros_like(y)
        for j,v in enumerate((self.pre,y,self.u[:,None,:],k0,a^k0,k1,b^k1,self.junk)):
            self.x |= v<<int(self.order[j])
        if disable=='shuffle':self.x=self.x[self.shuf]
        return self.x

    def response(self,v,pair):
        return BITS[np.array(pair)[v,None],self.addr_code]

    def cost(self,v,pair):
        sent=self.p^self.response(v,pair)^self.physical
        self.second=(sent!=self.tb).sum(1)
        return self.first+self.second+self.fee

    def totals(self,v):
        # The same per-submission cost, summed by each of the sixteen
        # independently addressable output cells. Equivalent to testing each
        # byte in each branch with the other byte held at its starting zero.
        z=(self.p^self.physical^self.tb).astype(np.int16)
        slot=(self.addr_code+8*v[:,None]).ravel()
        effect=np.bincount(slot,(1-2*z).ravel(),minlength=16).reshape(2,8)
        base=int(self.first.sum())+self.fee*self.n+int(z.sum())
        return (base+effect@BITS.T).astype(np.int64)

    def run(self,m,disable=''):
        x=self.prepare(m,disable)
        self.v,self.diff=vote(m['rule'],x,self.tie)
        if disable=='fixed':self.v=np.zeros(self.n,dtype=int)
        return self.cost(self.v,m['g'])
