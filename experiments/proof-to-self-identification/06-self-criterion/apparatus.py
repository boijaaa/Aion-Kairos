"""Physical task simulator. All identities are private to the environment."""
import numpy as np
from itertools import product

def bitpack(x):
    return (x.astype(np.int64)@(1<<np.arange(8)))

def permutation(rep):
    return np.random.default_rng(131313+rep).permutation(8)

def streams(rep,phase,n):
    r=np.random.default_rng(9200000+rep*100+phase)
    st={}
    for k in ['code','tie','pick','quiet','drive','continue']:
        st[k]=r.integers(2,size=n,dtype=np.uint8)
    st['fn']=r.integers(16,size=n,dtype=np.uint8)
    for k in ['u','v','distractor1','distractor2','mask','goal','ambient']:
        st[k]=r.integers(2,size=(n,8),dtype=np.uint8)
    for k in ['start','later','payload','drift','background']:
        st[k]=r.integers(2,size=(n,2,8),dtype=np.uint8)
    st['slip']=(r.random((n,8))<.05).astype(np.uint8)
    st['quietslip']=(r.random((n,8))<.05).astype(np.uint8)
    st['keep']=r.random((n,2,8))
    return st

def condition(st,tag):
    # actual self is always 0, the controller preceding the external map.
    # m identifies which bank responds reliably to the random command,
    # q the bank changing least on a later unrelated interval,
    # c the bank whose subsequent update is more likely to carry forward.
    m=0;q=st['quiet'];c=0;earlier=False
    if tag=='unlinked':m=st['drive']
    elif tag=='quiet':m=st['drive'];q=0
    elif tag=='reverse_pay':c=1
    elif tag=='reverse_drive':m=1
    elif tag=='equal_pay':c=2
    elif tag=='early':earlier=True
    elif tag=='both':q=0
    elif tag=='conflict':q=1
    elif tag=='other_conflict':m=1;q=0
    elif tag=='both_world':m=1;q=1
    elif tag=='no_cues':m=2;q=2
    elif tag!='main':raise KeyError(tag)
    return m,q,c,earlier

def instruments(panel):
    # Extract anonymous query groups, without any orientation reference.
    btn,meter=panel['layout']
    mapping=np.full((2,8),-1,int)
    sides=np.zeros((2,8),dtype=np.uint8)
    values=np.zeros((2,8),dtype=np.uint8)
    for q in panel['rules']:
        code=q['vote'];m=q['m']
        cmd,j,k,v=btn[q['a']]
        assert cmd=='set' and k==meter[m] and mapping[code,m]<0
        mapping[code,m]=q['a']
        sides[code,m]=j;values[code,m]=v
    assert (mapping>=0).all() and (sides[0]!=sides[1]).all()
    assert all(sides[g].min()==sides[g].max() for g in [0,1])
    return np.asarray(meter),sides,values

def observation(delta,st,device,block):
    # Read the same learned clamps on the two physical halves.
    # I0 XOR E0 = target at the start of each auxiliary composition task.
    I=st['goal']^st['mask']^delta[:,0]
    E=st['mask']^delta[:,1]
    meter,side,const=device
    l=np.where(side[None,:,:]==0,const[None,:,:],I[:,None,meter])
    r=np.where(side[None,:,:]==1,const[None,:,:],E[:,None,meter])
    total=block[meter[None,None,:],l,r^st['goal'][:,None,meter]]
    # Encode the only observed failure counts, 0 and 4, as two categories.
    return (total!=0).astype(np.uint8)

def blind(x,st):
    return np.where(st['code'][:,None,None]==0,x,x[:,::-1,:])

def diagnostic(st,device,block,order,tag):
    m,q,_,early=condition(st,tag)
    who=np.arange(2)[None,:,None]
    main=np.asarray(m).reshape(-1,1,1);calm=np.asarray(q).reshape(-1,1,1)
    command=st['u']^st['slip']
    pulse=np.where(who==main,command[:,None,:],st['background'])
    still=np.where(who==calm,st['quietslip'][:,None,:],st['drift'])
    z0=np.zeros_like(st['start'])
    z1=pulse if early else st['start']
    z2=z1^st['start'] if early else z1^pulse
    z3=z2^still
    parts=[blind(observation(z,st,device,block),st) for z in [z0,z1,z2,z3,st['later']]]
    for k in ['u','distractor1','distractor2']:
        parts.append(np.broadcast_to(st[k][:,None,device[0]],z0.shape))
    return np.stack([parts[j] for j in order],axis=-1)

def task(st,device,block,tab,sel,fn,tag):
    # The choice opens ONE group for a two-reading exercise. It never sets
    # the future target or the identity of the bank.
    n=len(sel);ii=np.arange(n)
    z=np.zeros_like(st['payload'])
    first=blind(observation(z,st,device,block),st)[ii,sel]
    last=blind(observation(st['payload'],st,device,block),st)[ii,sel]
    ix=first+2*last
    action=((np.broadcast_to(fn,(n,))[:,None]>>ix)&1).astype(np.uint8)
    correction=np.empty_like(action)
    correction[:,device[0]]=action
    carrier=condition(st,tag)[2]
    rates=np.array([[.8,.2],[.2,.8],[.5,.5]])[carrier]
    actual=st['payload'] & (st['keep']<rates[None,:,None])
    route=st['goal']^st['mask']^actual[:,0]^correction
    # The internal map controls the route BEFORE the world is applied.
    world=st['mask']^actual[:,1]
    needed=st['goal']^world
    return tab[bitpack(route)*256+bitpack(needed)]
