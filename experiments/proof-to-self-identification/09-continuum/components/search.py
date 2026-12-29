"""Generic local policy improvement. No simulator imports, change detector,
phase, named signals, target, identity labels or explicit parity functions."""
import numpy as np
from itertools import combinations

def grids(k):
    # Eight anonymized bits. Compress the observed training data by input.
    columns=[c for n in range(1,k+1) for c in combinations(range(8),n)]
    values=np.arange(256)
    idx=np.array([sum(((values>>u)&1)<<j for j,u in enumerate(c)) for c in columns])
    return columns,idx,idx+np.arange(len(idx))[:,None]*(1<<k)
GRIDS={k:grids(k) for k in (3,4)}

def learn_rule(x,choice,loss,k):
    # Choose the truth table maximizing a linear proxy for a low future loss
    # from random A/B choices. Each table cell is optimized independently.
    payoff=(loss.mean()-loss.astype(float))*(1.-2.*choice)
    w=np.repeat(payoff,x.shape[-1])
    hist=(np.bincount(x[:,0].ravel(),w,minlength=256)-
          np.bincount(x[:,1].ravel(),w,minlength=256))
    cols,idx,offset=GRIDS[k]
    sums=np.bincount(offset.ravel(),np.tile(hist,len(cols)),
              minlength=len(cols)*(1<<k)).reshape(len(cols),-1)
    score=np.maximum(sums,0).sum(axis=1)
    j=int(np.argmax(np.round(score,7)))
    table=(sums[j,:(1<<len(cols[j]))]>0).astype(np.uint8)
    return dict(cols=list(cols[j]),table=table.tolist())

def vote(rule,x,tie):
    index=0
    for j,c in enumerate(rule['cols']):index=index+(((x>>c)&1)<<j)
    totals=np.asarray(rule['table'],dtype=np.int64)[index].sum(-1)
    delta=totals[:,1]-totals[:,0]
    return np.where(delta==0,tie,delta>0).astype(int),delta

def remap(lut,inputs,previous):
    return ((int(lut)>>(inputs+4*previous))&1).astype(np.uint8)

def step(program,access,random,k,npropose=12,joint=False):
    # Same procedure at every step. No change flag, switching timer or
    # performance threshold. Trials returned by access are fresh and disjoint.
    # Vary one output-table entry at a time.
    a=[program]+[dict(program,lut=program['lut']^(1<<j)) for j in range(8)]
    cost=[access.test(m) for m in a]
    current=a[int(np.argmin(cost))]
    if joint:
        # Post-hoc timing control. Same trials as above. Apply all individually
        # beneficial changes at once, even when their joint effect is uncertain.
        mask=sum((1<<j) for j in range(8) if cost[j+1]<cost[0])
        current=dict(program,lut=program['lut']^mask)
    # Fit new anonymous observation rules from action and cost records.
    b=[current]
    pairs=random.choice(81,size=npropose,replace=False)
    for z in pairs:
        p=dict(current,buttons=[int(z//9),int(z%9)])
        x,choice,loss=access.explore(p)
        p['rule']=learn_rule(x,choice,loss,k)
        b.append(p)
    price=[access.test(m) for m in b]
    best=b[int(np.argmin(price))]
    return best, [round(float(v),6) for v in [cost[0],min(cost),price[0],min(price)]]
