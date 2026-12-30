from itertools import product
from match import read,Counter
from probe import T, LEGAL, X, DEPTHS, KEYS, prior_self, self_moves, moves, DN, FIRST_PAIR
import numpy as np

def step(v,actions):
    after=np.column_stack([v[:,d].min(axis=1) for d in DN])
    return np.take_along_axis(after,actions,axis=1)

def records(keys,v):
    best=v.argmin(axis=0)
    return Counter((x,)+keys[best[x]] for x in X)

def main():
    counts={d:Counter() for d in DEPTHS}
    obs=Counter(read())
    targeted=[]
    for t,ids in zip(T,LEGAL):
        keys=[KEYS[i] for i in ids]
        checked=[prior_self(t,k) for k in keys]
        old=np.array([self_moves(h) for h in checked])
        if any(k[:2]==FIRST_PAIR for k in keys):
            new=np.array([moves(k,h) for k,h in zip(keys,checked)])
            targeted.append((t,keys,old,new))
            continue
        v=np.broadcast_to(t,old.shape)
        for d in range(1,max(DEPTHS)+1):
            v=step(v,old)
            if d in counts:
                counts[d]+=records(keys,v)
    assert len(targeted)==1
    t,keys,old,new=targeted[0]
    print('first key old actions at singletons',[(x,int(old[0,x])) for x in [1,2,4,8]])
    for d in DEPTHS:
        results={}
        for s in product('ON',repeat=d):
            v=np.broadcast_to(t,old.shape)
            for a in reversed(s):
                v=step(v,old if a=='O' else new)
            model=counts[d]+records(keys,v)
            assert sum(model.values())==sum(obs.values())==1088
            k=sum((obs-model).values())
            results[''.join(s)]=k
            print('schedule',''.join(s),'mismatch',k,'start8 c3',keys[v[:,8].argmin()][-1])
        print('depth',d,'tested',len(results),'matching',[s for s,k in results.items() if k==0],
              'min mismatch including new', min(k for s,k in results.items() if 'N' in s))

if __name__=='__main__':
    main()
