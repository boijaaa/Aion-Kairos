"""Exact finite simulator. Inputs from the previously learned devices."""
from pathlib import Path
import json
import numpy as np
from apparatus import instruments,permutation,bitpack,streams,diagnostic,task
import selection
ROOT=Path(__file__).resolve().parent

def get_prior():
    panels=json.loads((ROOT/'prior/instruments.json').read_text())
    rules=json.loads((ROOT/'prior/frozen.json').read_text())
    return [(instruments(p),next(v for v in rules if v['rep']==i and v['train']=='main')) for i,p in enumerate(panels)]

def validate_prior(model,order):
    # Compile the old Boolean rule exactly on all possible inputs per channel.
    xs=np.arange(256)[:,None]>>np.arange(8)&1
    evidence=model['model']
    actual=np.array(evidence['table'])[selection.encode(xs[:,order].astype(np.uint8),evidence['cols'])]
    assert np.array_equal(actual,1^(xs[:,1]^xs[:,2]^xs[:,5]))
    assert model['decoder']==6

def cohort(rng,n):
    # An unknown route error d and a random XOR offset generate the two
    # preliminary instrument readings. The first task is corrected by output U.
    st=rng.integers(4,size=(n,8),dtype=np.uint8)
    d=((st&1)^(st>>1)).astype(np.uint8)
    h=rng.integers(2,size=n,dtype=np.int64)
    old=rng.binomial(8,.05,n)
    slip=(rng.random((n,8))<.05).astype(np.uint8)
    tie=rng.integers(2,size=n,dtype=np.int64)
    seen=rng.integers(2,size=n,dtype=np.int64)
    # Two isolated records of random updates for the three future tasks.
    # Precompute both costs in the simulator. Return one realized cost only.
    payload=rng.integers(256,size=(n,3,2),dtype=np.uint8)
    r0=rng.integers(5,size=(n,3,8),dtype=np.uint8)
    keep0=np.packbits(r0!=0,axis=2,bitorder='little').reshape(n,3)
    r1=rng.integers(5,size=(n,3,8),dtype=np.uint8)
    keep1=np.packbits(r1==0,axis=2,bitorder='little').reshape(n,3)
    desired=(payload[:,:,0]&keep0)^(payload[:,:,1]&keep1)
    return dict(st=st,d=d,h=h,old=old,slip=slip,tie=tie,seen=seen,
                payload=payload,desired=desired)
def prepare(b,lookup):
    t=b['desired'][:,:,None]^b['payload']
    b['future']=lookup[t].sum(axis=1,dtype=np.int64)
    return b
def scores(b,revealed=None):
    n=b['old'];h=b['h'];show=b['seen'] if revealed is None else revealed
    # Prior response from I has (8-n) matching sites. E either has the
    # identical response or the bitwise opposite one. Random anonymous order.
    return np.where((show==1)&(h==1),n,8-n),np.where((show==1)&(h==0),n,8-n)

def operate(b,r,u,s0,s1,lookup,world='replay'):
    # Simulate both anonymous responses before selecting the accessible group.
    h=b['h'];err=b['slip']
    selfresp=u^err
    outside=(r if world!='live' else u)^err
    vi=(selfresp==u).sum(axis=1)
    ve=(outside==u).sum(axis=1)
    s=s0-s1
    if world!='blind':s=s+np.where(h==0,vi-ve,ve-vi)
    pick=np.where(s==0,b['tie'],s<0)
    index=(pick!=h).astype(int)
    after=b['future'][np.arange(len(h)),index]
    miss=np.packbits(u^b['d'],axis=1,bitorder='little').reshape(-1)
    now=lookup[miss]
    return dict(now=now,after=after,total=now+after,good=1-index,
                tie=(s==0).astype(int),gap=s,vi=vi,ve=ve)

def evaluation(rep,seed,n,dev,rule,block,table):
    # Evaluate with actual instruments and old action selection, no training
    # surrogate. All four tasks use fresh states. The order of groups stays fixed.
    rng=np.random.default_rng(2710000+seed*100+rep)
    b=cohort(rng,n)
    true_index=int(np.flatnonzero(dev[1][:,0]==1)[0])
    b['code']=b['h']^true_index
    b['goal']=rng.integers(256,size=n)
    outcomes=np.zeros((n,2),dtype=np.int64)
    for j in range(3):
        st=streams(rep,seed*3+j,n)
        st['code']=b['code'].astype(np.uint8)
        p=st['payload']
        future=p&(st['keep']<np.array([.8,.2])[None,:,None])
        b['payload'][:,j,:]=np.packbits(p,axis=-1,bitorder='little').squeeze(-1)
        b['desired'][:,j]=bitpack(future[:,0]^future[:,1])
        for group in [0,1]:
            outcomes[:,group]+=task(st,dev,block,table,b['h']^group,rule['decoder'],'main')
    b['future']=outcomes
    assert np.array_equal(table[((b['payload']^b['desired'][:,:,None]).astype(int))].sum(1),outcomes)
    # Re-play a previous action, random order of groups. Preserve every
    # physical channel's noise bit. The previous planned action is arbitrary.
    b['past']=streams(rep,seed*3+3,n)
    b['old']=b['past']['slip'].sum(axis=1,dtype=np.int64)
    b['past']['code']=b['code'].astype(np.uint8)
    b['actual']=streams(rep,seed*3+4,n)
    b['actual']['slip']=b['slip']
    b['actual']['code']=b['code'].astype(np.uint8)
    return b

def exact_votes(st,rep,device,rule,block):
    x=diagnostic(st,device,block,permutation(rep),'main')
    m=rule['model']
    z=selection.encode(x,m['cols'])
    return np.asarray(m['table'])[z].sum(2)

def audit(b,rep,dev,rule,block,table,r,u,show,w,ret):
    prev=b['past']
    prev['background'][:,1]=prev['u']^prev['slip']^show
    v=exact_votes(prev,rep,dev,rule,block)
    p,q=scores(b,show)
    assert np.array_equal(p,v[:,0]) and np.array_equal(q,v[:,1])
    st=b['actual'];st['u']=u;st['background'][:,1]=(u if w=='live' else r)^b['slip']
    new=exact_votes(st,rep,dev,rule,block)
    if w!='blind':v=v+new
    assert np.array_equal(v[:,0]-v[:,1],ret['gap'])
    actual=b['goal']^bitpack(b['d'])^bitpack(u)
    assert np.array_equal(table[256*actual+b['goal']],ret['now'])
