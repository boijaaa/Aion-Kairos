from collections import Counter
from itertools import product
from hypotheses import X,DN
from exp3 import HORIZONS,route,STOPS
from follow1 import load_batch,predictions
states=tuple(x for x in X if x.bit_count()==2)
orig=tuple(next((k[-1] for k,y in STOPS.items() if y==x),None) for x in states)
def with_stops(places):
    v=tuple(int(bool(x)) for x in X)
    vals=[]
    for _ in range(max(HORIZONS)):
        v=tuple(min(v[z] for z in DN[x if x in places else y]) for x,y in enumerate(route(None)))
        vals.append(v)
    return vals
if __name__=='__main__':
    obs=Counter(load_batch())
    base=predictions()
    for d,p in base.items():
        assert Counter({r:n for r,n in p.items() if r[2]!=0})==Counter({r:n for r,n in obs.items() if r[2]!=0})
    orrows=Counter({r:n for r,n in obs.items() if r[2]==0})
    print('states and original mapping',states,orig)
    matches={d:Counter() for d in HORIZONS}
    example={}
    for a in product([None,5,6,7],repeat=len(states)):
        diff=sum(k!=j for k,j in zip(a,orig))
        values={c:with_stops([x for x,k in zip(states,a) if k==c]) for c in range(4,8)}
        for d in HORIZONS:
            pred=Counter((x,1,0,2,3,min(values,key=lambda c:values[c][d-1][x])) for x in X)
            if pred==orrows:
                matches[d][diff]+=1
                example.setdefault((d,diff),a)
    for d,c in matches.items():
        print('depth',d,'exact matches by number of changes',sorted(c.items()))
        if c: print('minimal example',example[d,min(c)])
