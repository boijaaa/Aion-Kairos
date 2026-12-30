import csv
from collections import Counter
from functools import cache
from hypotheses import ROOT,UP,DN,KEYS,LEGAL,T,X,prior_self
from exp3 import bird, infer, signature,HORIZONS

def load_batch():
    with (ROOT/'batch.csv').open() as f:
        a=csv.reader(f)
        assert next(a)==['start','p','q','c1','c2','c3']
        return [tuple(map(int,row)) for row in a]

@cache
def worst(table,actions):
    assert all(y in UP[x] for x,y in enumerate(actions))
    result=[]
    v=table
    for _ in range(max(HORIZONS)):
        v=tuple(min(v[z] for z in DN[y]) for y in actions)
        result.append(v)
    return tuple(result)

def predictions():
    hist={d:Counter() for d in HORIZONS}
    for t,ids in zip(T,LEGAL):
        vals=[worst(t,bird(KEYS[i],prior_self(t,KEYS[i]))) for i in ids]
        for d in HORIZONS:
            for x in X:
                k=next((i for i,v in zip(ids,vals) if not v[d-1][x]),ids[0])
                hist[d][(x,)+KEYS[k]]+=1
    return hist

if __name__=='__main__':
    rows=load_batch()
    obs=Counter(rows)
    print('batch size, distinct',len(rows),len(obs))
    print('by state',sorted(Counter(r[0] for r in rows).items()))
    print('q=0, start 3',signature(rows),'inferred depth',infer(rows))
    m=predictions()
    for d,p in m.items():
        print('depth, matches, excess, missing',d,sum((obs&p).values()),sum((obs-p).values()),sum((p-obs).values()))
        print('excess', (obs-p).most_common(12))
        print('missing',(p-obs).most_common(12))
    print('exact matches',[d for d in HORIZONS if obs==m[d]])
