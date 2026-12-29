"""Finite 16-latch model. This changes no program source or host resources.
The environment, never the predictor, implements all of the links below.
"""
from random import Random
from learner import emit
CHANNELS=16
VISIBLE=255
HORIZON=48

def frame(prev,token,current,variant):
    if variant=='last_only':return (current,)
    if variant=='no_symbol':return prev,current
    if variant=='no_previous_loss':return token,current
    return prev,token,current

def dispatch(token,table):
    # Physical pair order is also determined by the current channel preference.
    return token^((table>>(token//2))&1)

def examples(scores,seed,episodes,variant='intact',steps=48,loop=True):
    r=Random(seed)
    perm=list(range(CHANNELS))
    for _ in range(episodes):
        r.shuffle(perm)
        current=r.randrange(65536)
        target=r.randrange(256)
        err=scores[(current&VISIBLE)*256+target]
        prev=token=-1
        for i in range(steps):
            a=r.randrange(CHANNELS)
            b=dispatch(a,current) if loop else a
            current^=1<<perm[b]
            new=scores[(current&VISIBLE)*256+target]
            yield frame(prev,token,err,variant),a,new
            prev,token,err=err,a,new

def environment(seed):
    r=Random(seed)
    perm=list(range(CHANNELS));r.shuffle(perm)
    internal=r.randrange(65536)
    target=r.randrange(256)
    coins=[r.random() for _ in range(HORIZON)]
    noise=[r.randrange(CHANNELS) for _ in range(HORIZON)]
    return (tuple(perm),internal,target,coins,noise)

def play(policy,scores,wd,mode='inside',variant='intact',forced=None,yoked=None):
    wire,initial,target,coins,noise=wd
    def loss(p,e):
        return scores[(p&VISIBLE)*256+(target^(e&VISIBLE))]
    inner=initial
    outer=0
    costs=[loss(inner,outer)]
    actions=[];signals=[];latches=[]
    for t,u in enumerate(coins):
        inp=costs if yoked is None else yoked
        context=frame(inp[t-1] if t else -1,actions[-1] if t else -1,inp[t],variant)
        a=emit(policy,context,u,CHANNELS) if forced is None else forced[t]
        if mode=='heuristic' and t and inp[t]>inp[t-1]:a=actions[-1]
        if mode=='ban_after_rise' and t and inp[t]>inp[t-1] and a==actions[-1]:
            a=(a+1+noise[t]%15)%16
        actions.append(a)
        # An external swap composed with the subject's swap is the XOR of
        # the two maps. In the external twin the subject remains unchanged.
        b=dispatch(a,inner)
        if mode=='outside':b=dispatch(b,outer)
        if mode=='fixed_dispatch':b=dispatch(a,initial)
        signals.append(b)
        j=wire[b]
        if mode=='resample':j=noise[t]
        latches.append(j)
        if mode=='outside':outer^=1<<j
        elif mode=='locked':pass
        elif mode=='one_way':
            # Repeating the same physical signal sets the same value again.
            mask=1<<j
            inner=(inner|mask) if b&1 else (inner&~mask)
        elif mode in ('inside','resample','fixed_dispatch','ban_after_rise','heuristic'):
            inner^=1<<j
        else:raise ValueError(mode)
        costs.append(loss(inner,outer))
    changed=sum(dispatch(q,inner)!=dispatch(q,initial) for q in range(16))
    return dict(initial=initial,target=target,inner=inner,outer=outer,loss=costs,
                actions=actions,signals=signals,latches=latches,
                transplant=loss(inner,0),reset=loss(initial,outer),changed=changed)
