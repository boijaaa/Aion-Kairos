from match import read, Counter, ROOT, csv
from probe import simulate, T, X, LEGAL, KEYS, DN, prior_self, self_moves
import numpy as np

def compare():
    data=Counter(read())
    with (ROOT / 'public.csv').open(newline='') as f:
        lines=csv.reader(f)
        next(lines)
        old=Counter(tuple(map(int,r)) for r in lines)
    print('public vs batch matched',sum((old&data).values()),'public only',sum((old-data).values()),'batch only',sum((data-old).values()))
    print('all observations with pair (1,0)',sorted((r[0],r[-1]) for r in data.elements() if r[1:3]==(1,0)))
    h=12
    for new in (False,True):
        counts=[Counter() for _ in range(h)]
        for t,ids in zip(T,LEGAL):
            keys=[KEYS[i] for i in ids]
            if new and keys[0][:2]==(1,0):
                from probe import moves
                actions=np.array([moves(k,prior_self(t,k)) for k in keys])
            else:
                actions=np.array([self_moves(prior_self(t,k)) for k in keys])
            v=np.broadcast_to(t,actions.shape)
            for i in range(h):
                after=np.column_stack([v[:,d].min(axis=1) for d in DN])
                v=np.take_along_axis(after,actions,axis=1)
                best=v.argmin(axis=0)
                counts[i].update((x,)+keys[best[x]] for x in X)
                if new and keys[0][:2]==(1,0):
                    print('start 8',i+1,'keys 1 and 2 scores',v[0,8],v[1,8],'selected',keys[best[8]])
        print('model',('new' if new else 'original'),'mismatch for depths 1..12',[sum((data-c).values()) for c in counts])
        print('matching depths',[i+1 for i,c in enumerate(counts) if c==data])

if __name__=='__main__':
    compare()
