"""Learner sees public pairs (initial input, visible dossier ID). No latent row or outcome."""
import numpy as np
from collections import Counter
from math import log
from functools import cache
from types import SimpleNamespace as NS
from hypotheses import T,X,LEGAL,KEYS,SET,C,UP,SAFE
import odc_parity
from sie_core import Action,Explorer,State,Model

class Search:
    def __init__(self,names,policies):
        self.names=names
        self.A=policies
        self.counts=[[Counter(map(int,row[:,x])) for x in X] for row in policies]
        self.basic=[j for j,(field,*_) in enumerate(names) if field in ('order','density','distance','number')]

    def fit(self,observations):
        data=Counter(observations)
        # Fixed 1% uniform contamination prevents a single unseen pattern having log zero.
        scores=[sum(n*log(.99*hist[x][k]/len(T)+.01/len(KEYS)) for (x,k),n in data.items())
                for hist in self.counts]
        def win(js):
            v=max(scores[j] for j in js)
            return [j for j in js if scores[j]>=v-1.e-8]
        return win(range(len(scores))),win(self.basic),scores

def freq_fit(data):
    counts=[Counter(k for a,k in data if a==x) for x in X]
    # Smooth with one virtual observation per key in the global menu.
    z=np.array([[len(row)+sum(v for k,v in counts[x].items() if k in SET[w]) for w,row in enumerate(LEGAL)] for x in X])
    return counts,z

@cache
def compatible(p,q):
    return [i for i,t in enumerate(T) if t[p] and not t[q]]

@cache
def certificate(p,q,w,kept):
    nodes=[NS(id=k) for k in ('ref','success','failure','match')]
    def e(i,k,b):
        return NS(id=str(i),left='ref',right=k,twist=int(b),origin='internal',
                  relation='xor',explanation=k,evidence_ids=())
    edges=[e(j,name,val) for j,(name,val) in enumerate([
        ('success',1),('failure',0),('match',1),('success',T[w][p]),('failure',T[w][q]),('match',kept)])]
    s=odc_parity.solve(nodes,edges)
    assert odc_parity.validate_certificate(nodes,edges,s)
    return s['consistent']

@cache
def target(x,support):
    engine=Explorer(Model(State({'coverage':0.}),horizon=1))
    scores=[sum(C[j]*int(SAFE[j,y]) for j in support) for y in UP[x]]
    total=sum(C[j] for j in support)
    ranking,_=engine.rank([Action(str(i),deltas={'coverage':v/total},cost=0.) for i,v in enumerate(scores)])
    return UP[x][int(ranking[0].action.name)] if ranking else x

def decode(x,k,policy):
    p,q,*_=KEYS[k]
    candidates=compatible(p,q)
    h=[w for w in candidates if certificate(p,q,w,policy is None or policy[w,x]==k)]
    fallback=not h
    if not h:h=candidates
    hidden=''
    for i in X:
        if i in KEYS[k]:
            hidden+='-'
        else:
            bits={T[w][i] for w in h}
            hidden+=str(bits.pop()) if len(bits)==1 else '?'
    return target(x,tuple(h)),hidden,int(fallback)
