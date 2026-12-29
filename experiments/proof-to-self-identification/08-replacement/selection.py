"""Input: randomized choices, anonymous bits and subsequent total task errors.
No dynamics, side metadata, timing semantics or evaluation labels."""
import numpy as np
from itertools import combinations

def decoder(index,errors):
    # 16 possible truth tables for two successive binary instrument readings.
    avg=np.bincount(index,weights=errors,minlength=16)/np.bincount(index,minlength=16)
    return int(np.argmin(avg)),[round(float(v),6) for v in avg]

def encode(x,cols):
    z=np.zeros(x.shape[:-1],dtype=np.uint8)
    for j,c in enumerate(cols):z|=x[...,c]<<j
    return z

def fit(x,choices,errors):
    # The criterion is a local Boolean expression shared across slots.
    # Maximize observed covariance of its count difference with centered
    # randomized payoff. Search all truth tables up to arity three. For
    # each column set the objective is linear in the individual truth bits.
    # Therefore each positive coefficient is set to one, the others to zero.
    val=(errors.mean()-errors.astype(float))*(1.-2.*choices)
    reward=np.repeat(val,x.shape[2])
    best=None
    for arity in (1,2,3):
        for c in combinations(range(x.shape[-1]),arity):
            z=encode(x,c)
            a=np.bincount(z[:,0].ravel(),weights=reward,minlength=1<<arity)
            b=np.bincount(z[:,1].ravel(),weights=reward,minlength=1<<arity)
            table=(a-b>0).astype(int)
            score=float((a-b)@table/len(x))
            if best is None or score>best['score']+1e-8:
                best=dict(cols=list(c),table=table.tolist(),score=round(score,10))
    return best

def choose(model,x,coins):
    z=encode(x,model['cols'])
    totals=np.asarray(model['table'])[z].sum(axis=2)
    diff=totals[:,1]-totals[:,0]
    return np.where(diff==0,coins,diff>0).astype(np.uint8),diff
