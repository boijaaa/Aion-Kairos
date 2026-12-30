from collections import Counter
from hypotheses import DN, X, T, LEGAL, KEYS
from exp3 import route,STOPS
from follow1 import load_batch,predictions

def or_preds():
    t,=[t for t in T if t==tuple(int(x>0) for x in X)]
    keys=[KEYS[k] for k in LEGAL[T.index(t)]]
    # All keys after the first four have the same policy as the first.
    assert not set(keys[4:])&set(STOPS)
    keys=keys[:4]
    actions=[route(STOPS.get(k)) for k in keys]
    values=(t,)*len(keys)
    out=[]
    seen={}
    while values not in seen:
        seen[values]=len(out)
        out.append([keys[min(range(len(keys)),key=lambda j:values[j][x])][-1] for x in X])
        values=tuple(tuple(min(v[z] for z in DN[y]) for y in act) for act,v in zip(actions,values))
    print('depth repeats from',len(out),'back to',seen[values])
    return out

if __name__=='__main__':
    obs=Counter(load_batch())
    orrows={x:c for (x,p,q,a,b,c) in obs if not q}
    preds=or_preds()
    print('x   observed   c-by-depth(from 0)   feasible-depths(from 2)')
    for x in X:
        print(x,orrows[x],[p[x] for p in preds],[d for d,p in enumerate(preds) if d>=2 and p[x]==orrows[x]])
    for d,p in predictions().items():
        modified=Counter()
        for k,n in p.items():
            key=k[:-1]+(6,) if k[1:]==(1,0,2,3,5) else k
            modified[key]+=n
        print('depth, mismatch after 5->6',d,sum((obs-modified).values()))
