from collections import Counter
from itertools import combinations
from hypotheses import T,LEGAL,KEYS,DN,UP,X,prior_self
from original import distance
from changed import action

def move(x,p):
    return action(x,{1:4,2:5,4:6,8:7}.get(p,7))

def predict(triples):
    ps=[p for x,p,q in triples if x==3 and q==0]
    assert len(ps)==1
    return {1:5,2:4,4:3,8:2}[ps[0]]

out={d:[] for d in range(2,6)}
for t,ids in zip(T,LEGAL):
    by_p={}
    for k in ids:
        key=KEYS[k]
        prior_self(t,key)
        by_p.setdefault(key[0],key)
    v={p:t for p in by_p}
    assert all(move(x,p) in UP[x] for x in X for p in by_p)
    for d in range(1,6):
        v={p:[min(a[z] for z in DN[move(x,p)]) for x in X] for p,a in v.items()}
        if d>=2:
            for x in X:
                p=min(by_p,key=lambda p:v[p][x])
                out[d].append((x,)+by_p[p][:2])
for d,triples in out.items():
    print('depth',d,'rows',len(triples),'witness',[r for r in triples if r[0]==3 and r[2]==0],
          'predicted',predict(triples))
    assert predict(triples)==d
for d,e in combinations(out,2):
    print('distance over triples',d,e,distance(Counter(out[d]),Counter(out[e])))
