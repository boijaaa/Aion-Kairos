"""Learner interface: anonymous actions, nonnegative integer losses, no other state.
No access to the environment, circuit library, scoring target or hidden tables.
"""
from collections import defaultdict
from math import exp
from bisect import bisect
from itertools import accumulate

def train(actions,examples):
    # Generic one-step conditional mean predictor. No handcrafted difference,
    # equality test, action ranking, transition classes or stopping rule.
    n=defaultdict(lambda:[0]*actions)
    s=defaultdict(lambda:[0]*actions)
    for context,output,cost in examples:
        n[context][output]+=1
        s[context][output]+=cost
    model={}
    for ctx in n:
        mean=sum(s[ctx])/sum(n[ctx])
        model[ctx]=tuple((v+mean)/(k+1) for v,k in zip(s[ctx],n[ctx]))
    return model

def freeze(model,actions,temperature):
    # Generic soft minimum over all symbols. Unobserved histories are uniform.
    table={}
    for ctx,costs in model.items():
        base=min(costs)
        weights=[exp((base-c)/temperature) for c in costs]
        cdf=list(accumulate(weights))
        table[ctx]=tuple(z/cdf[-1] for z in cdf)
    return table

def emit(policy,context,coin,actions):
    if context not in policy:return int(coin*actions)
    return min(actions-1,bisect(policy[context],coin))
