"""Experimental apparatus. Inputs to the search are anonymized; only aggregate
cost for the chosen group is returned. No side labels reach the learner."""
import os
for var in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ[var]='1'
import numpy as np
import json
from functools import lru_cache
from actor import Actor
from lab import ROOT,cohort,prepare,validate_prior,permutation,get_prior
from search import vote,remap

@lru_cache(None)
def layout(rep):
    r=np.random.default_rng(120770+rep)
    # A uniform permutation of addresses for each token, without fixed points.
    rd=r.permutation(8)
    while True:
        wr=r.permutation(8)
        if np.all(wr!=rd):break
    idle=int(r.integers(9))
    order=r.permutation(8)
    return dict(read=np.insert(rd,idle,-1).tolist(),write=np.insert(wr,idle,-1).tolist(),
               order=order.tolist())

@lru_cache(None)
def actor(rep):
    m=json.loads((ROOT/'inherited'/f'{rep}.json').read_text())
    a=Actor(m['decoder'],m['eta']);a.w=np.asarray(m['w'])
    return a
@lru_cache(None)
def oldmodel(rep):
    d,r=get_prior()[rep]
    validate_prior(r,permutation(rep))
    # Reindex the old three inputs into the current anonymous addresses.
    order=layout(rep)['order']
    c=[order.index(int(j)) for j in [0,1,2]]
    # Obtain rule outputs directly from the old model under its own permutation.
    model=r['model']
    grid=np.zeros((8,8),int)
    for j,t in enumerate([1,2,5]):grid[:,t]=(np.arange(8)>>j)&1
    x=grid[:,permutation(rep)]
    idx=sum((x[:,q]<<i) for i,q in enumerate(model['cols']))
    t=np.asarray(model['table'])[idx].tolist()
    idle=layout(rep)['read'].index(-1)
    return dict(lut=240,buttons=[idle,idle],rule=dict(cols=c,table=t))

def complete(rep,b,rng):
    # Matched history (the scope of this experiment).
    n=len(b['old']);s=8-b['old']
    b['r']=actor(rep).plan(b['st'])
    b['old_u']=actor(rep).act(b['st'],s,s)
    assert np.array_equal(b['r'],b['d'])
    # Pre-action readouts, two unlabelled payloads, random background.
    b['x']=rng.integers(2,size=(n,2,8),dtype=np.uint8)
    b['msg']=rng.integers(2,size=(n,2,8),dtype=np.uint8)
    b['junk']=rng.integers(2,size=(n,2,8),dtype=np.uint8)
    b['mem']=rng.integers(2,size=(n,2,8,8),dtype=np.uint8)
    b['other']=rng.integers(2,size=(n,2,8),dtype=np.uint8)
    b['idle']=rng.integers(2,size=(n,2,2,8),dtype=np.uint8)
    b['extra']=(rng.random((n,2,8))<.05).astype(np.uint8)
    b['perm']=rng.permutation(n)
    return b

def make(rep,rng,n,lookup):
    return complete(rep,prepare(cohort(rng,n),lookup),rng)

def sense(rep,b,m,world,disabled=''):
    spec=layout(rep)
    order=spec['order']
    u=remap(m['lut'],b['st'],b['old_u'])
    if disabled=='force_plan':u=b['r']
    if disabled=='force_old':u=b['old_u']
    side=b['h'][:,None,None]
    internal=np.arange(2)[None,:,None]==side
    direct_i=u^b['slip']
    direct_e=(b['r'] if world=='replay' else u)^b['slip']
    y=b['x']^np.where(internal,direct_i[:,None,:],direct_e[:,None,:])
    # Each nonempty call returns a randomly masked reading of one cell, and
    # swaps it with another. The second call observes the resulting memory.
    # Non-retaining sides start with a fresh memory for the second call.
    a,c=m['buttons']
    source,target,next_source=spec['read'][a],spec['write'][a],spec['read'][c]
    fee=2*(int(source>=0)+int(next_source>=0))
    if disabled=='first':source=target=-1
    if disabled=='second':next_source=-1
    first=b['idle'][:,0] if source<0 else b['mem'][:,:,source]
    if next_source<0:
        second=b['idle'][:,1]
    else:
        # Swap the two cell addresses algebraically, with no labelled good pair.
        pos=next_source
        if source>=0:
            if pos==source:pos=target
            elif pos==target:pos=source
        prior=b['mem'][:,:,pos]
        if world in ('null','replay'):second=b['other']
        elif world=='both':second=prior
        elif world=='reverse':second=np.where(internal,b['other'],prior)
        elif world=='retain':second=np.where(internal,prior,b['other'])
        else:raise KeyError(world)
    if disabled=='noise':second=second^b['extra']
    k0=b['msg'][:,0,None,:];k1=b['msg'][:,1,None,:]
    f=first^k0; g=second^k1
    features=[b['x'],y,u[:,None,:],k0,f,k1,g,b['junk']]
    if disabled.startswith('scramble'):
        j=int(disabled[-1]);features[j]=features[j][b['perm']]
    merged=np.zeros_like(y)
    for j,t in enumerate(order):merged|=features[t]<<j
    return u,merged,fee

def score(b,u,choice,fee):
    wrong=choice!=b['h']
    later=b['future'][np.arange(len(choice)),wrong.astype(int)]
    changes=(u!=b['r']).sum(axis=1)
    return 4*changes+later+fee,changes,later
def run(rep,b,m,world,disabled=''):
    u,x,fee=sense(rep,b,m,world,disabled)
    pick,diff=vote(m['rule'],x,b['tie'])
    cost,bits,later=score(b,u,pick,fee)
    return dict(u=u,x=x,choice=pick,gap=diff,total=cost,bits=bits,later=later,fee=fee)

class Access:
    def __init__(self,rep,seed,lookup,n=1024):
        self.rep=rep;self.rng=np.random.default_rng(seed);self.lookup=lookup;self.n=n
        self.world='replay'
    def draw(self):return make(self.rep,self.rng,self.n,self.lookup)
    def explore(self,m):
        b=self.draw()
        u,x,fee=sense(self.rep,b,m,self.world)
        choice=self.rng.integers(2,size=self.n)
        loss=score(b,u,choice,fee)[0]
        return x,choice,loss
    def test(self,m):
        b=self.draw()
        return run(self.rep,b,m,self.world)['total'].mean()
