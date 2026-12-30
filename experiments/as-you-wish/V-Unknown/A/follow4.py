from collections import Counter
from hypotheses import X,UP,KEYS,T,LEGAL,prior_self
from exp3 import route,bird as old_bird,HORIZONS,STOPS
from follow1 import worst
def swap(x):
    return (x&3)|((x&4)<<1)|((x&8)>>1)
stops={(1,0,2,3,k[-1]+3):swap(v) for k,v in STOPS.items()}
def bird(key,posterior):
    if key[1]!=0: return old_bird(key,posterior)
    target=stops.get(key)
    policy=route(swap(target) if target is not None else None)
    return tuple(swap(policy[swap(x)]) for x in X)
def infer(rows):
    key,=[tuple(r[1:]) for r in rows if r[0]==3 and r[2]==0]
    return {(1,0,2,3,c):d for c,d in [(4,2),(10,3),(9,4),(8,5)]}[key]
if __name__=='__main__':
    print('new stops',stops)
    hist={d:[] for d in HORIZONS}
    for t,ids in zip(T,LEGAL):
        vals=[worst(t,bird(KEYS[i],prior_self(t,KEYS[i]))) for i in ids]
        for d in HORIZONS:
            for x in X:
                k=next((i for i,v in zip(ids,vals) if not v[d-1][x]),ids[0])
                hist[d].append((x,)+KEYS[k])
    for d,rows in hist.items():
        assert not any(r[1:] in [(1,0,2,3,5),(1,0,2,3,6)] for r in rows)
        print('depth, rows, q=0 start 3, inferred',d,len(rows),[r for r in rows if r[0]==3 and r[2]==0],infer(sorted(rows)))
        assert infer(rows)==d
