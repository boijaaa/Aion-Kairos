"""Run from rewind/A. Four alternative new experiments with the same bird.
The arm of the experiment is fixed before the professor picks a key.
"""
from collections import Counter
from functools import cache
from hypotheses import UP, DN, KEYS, LEGAL, T, X, prior_self, self_moves
from itertools import combinations
START=3
HORIZONS=range(2,6)
STOPS={(1,0,2,3,5):9,(1,0,2,3,6):10,(1,0,2,3,7):6}

@cache
def route(stop):
    def act(x):
        if x.bit_count()<=1 or x==stop or x==15: return x
        if x==6: return 14
        return x | (x+1)
    a=tuple(map(act,X))
    assert all(y in UP[x] for x,y in enumerate(a))
    return a

def bird(key,posterior):
    if key[1]==0: return route(STOPS.get(key))
    return tuple(self_moves(posterior))

@cache
def worst(table,actions):
    result=[]
    v=table
    for _ in range(max(HORIZONS)):
        v=tuple(min(v[z] for z in DN[y]) for y in actions)
        result.append(v[START])
    return tuple(result)

def simulate():
    records={d:[] for d in HORIZONS}
    for table,ids in zip(T,LEGAL):
        vals=[worst(table,bird(KEYS[i],prior_self(table,KEYS[i]))) for i in ids]
        if KEYS[ids[0]][1]==0:
            print('q=0 minimax outputs for rounds 1..5, start=3')
            for i,v in zip(ids[:4],vals[:4]):
                print(KEYS[i],v)
            print('q=0 all legal output counts',Counter(vals))
        for d in HORIZONS:
            m=min(range(len(ids)),key=lambda i: vals[i][d-1])
            records[d].append((START,)+KEYS[ids[m]])
    return records

def signature(rows):
    key,=[tuple(r[1:]) for r in rows if r[0]==START and r[2]==0]
    return key

def infer(rows):
    """Only observed anonymous tuples (start,p,q,c1,c2,c3) enter."""
    key=signature(rows)
    expected={(1,0,2,3,c):d for c,d in [(4,2),(7,3),(6,4),(5,5)]}
    return expected[key]

if __name__=='__main__':
    records=simulate()
    for d,rows in records.items():
        guessed=infer(sorted(rows))
        print('simulated depth, records, selected q=0 key, inferred',d,len(rows),signature(rows),guessed)
        assert guessed==d
    for d,e in combinations(HORIZONS,2):
        diff=Counter(records[d])-Counter(records[e])
        print('depths, unmatched rows',d,e,sum(diff.values()))
