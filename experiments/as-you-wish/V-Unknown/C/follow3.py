from collections import Counter
import numpy as np
from hypotheses import T,KEYS,LEGAL,X,DN,UP
from changed import action
from follow1 import load
from original import distance

# For a fixed c3 all legal keys have the same actions. Retain the first of each.
def short(ids):
    values={}
    for j in ids:
        values.setdefault(KEYS[j][-1],j)
    return list(values.values())
ids=[short(l) for l in LEGAL]
ids=np.array([l+[l[-1]]*(16-len(l)) for l in ids])
cs=np.array([k[-1] for k in KEYS])[ids]
n=np.arange(len(T))[:,None,None]
x=np.arange(16)[None,None,:]
dn=np.array([a+[a[0]]*(5-len(a)) for a in DN])
def worlds(A):
    v=np.broadcast_to(np.array(T)[:,None,:],(len(T),16,16))
    for d in range(1,6):
        by_move=np.min(v[:,:,dn],axis=-1)
        v=by_move[:,np.arange(16)[:,None],A]
        if d>=2:
            scores=v[n,cs[:,:,None],x]
            chosen=ids[n[:,:,0],scores.argmin(axis=1)]
            yield d,Counter((a,)+KEYS[k] for row in chosen for a,k in enumerate(row))

if __name__=='__main__':
    obs=Counter(load('batch.csv'))
    A=np.array([[action(x,c) for x in X] for c in X])
    for d,ref in worlds(A):
        assert ref==Counter(load(f'new_{d}.csv'))
        replacements=[]
        for a in X:
            for b in X:
                if a!=b and Counter((*r[:-1],b if r[-1]==a else r[-1]) for r in ref.elements())==obs:
                    replacements.append((a,b))
        print('depth',d,'one global c3 replacement',replacements)
    by_depth={d:[] for d in range(2,6)}
    for c in range(2,16):
        for state in X:
            for y in UP[state]:
                if y==A[c,state]: continue
                new=A.copy()
                new[c,state]=y
                for d,ref in worlds(new):
                    by_depth[d].append((distance(obs,ref),state,c,int(A[c,state]),y))
    for d,errors in by_depth.items():
        print('depth',d,'trials',len(errors),'min distance',min(errors)[0],
              'exact (state,c3,from,to)',[e[1:] for e in errors if not e[0]])
