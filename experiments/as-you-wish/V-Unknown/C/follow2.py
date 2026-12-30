from collections import Counter
from hypotheses import T,LEGAL,KEYS,DN,X
from changed import action
from follow1 import load
from original import distance

def simulate():
    lost=[{x for x in X if t[x]==0} for t in T]
    out=[[] for _ in range(17)]
    for t,ids,bad in zip(T,LEGAL,lost):
        keys=[KEYS[i] for i in ids]
        by_c={}
        for k in keys:
            by_c.setdefault(k[-1],k)
        loss={c:bad for c in by_c}
        for d in range(17):
            out[d].append([(x,)+next((k for c,k in by_c.items() if x in loss[c]),keys[0]) for x in X])
            updated={c:{x for x in X if f.intersection(DN[action(x,c)])} for c,f in loss.items()}
            if d>=15: assert updated==loss
            loss=updated
    return out

if __name__=='__main__':
    obs=Counter(load('batch.csv'))
    sims=simulate()
    refs=[Counter(r for table in world for r in table) for world in sims]
    for d in range(2,6):
        assert refs[d]==Counter(load(f'new_{d}.csv'))
    print('all distances from depth 0 to 16',[distance(obs,ref) for ref in refs])
    for x in X:
        ds=[sum(n for key,n in (obs-ref).items() if key[0]==x) for ref in refs]
        candidates=[d for d,s in enumerate(ds) if s==0]
        pair=[k for k in obs if k[:3]==(x,1,0)]
        compatible=[d for d,ref in enumerate(refs) if all(ref[k]==obs[k] for k in pair)]
        print('start',x,'matches',candidates,'min',min(ds),'pair',pair,'allowed',compatible)
    print('pair (1,0) trajectory matched by', [d for d,ref in enumerate(refs) if all(ref[k]==obs[k] for k in obs if k[1:3]==(1,0))])
