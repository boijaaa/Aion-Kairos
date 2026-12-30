"""Run the new, announced bird strategy against four hypothetical professors."""
from itertools import combinations
from collections import Counter
from random import Random
from hypotheses import T, LEGAL, KEYS, DN, UP, prior_self, self_moves, X
import numpy as np

DEPTHS = (2,3,4,5)
START = 7
FIRST_PAIR = (1,0)

def intervention(x, c3):
    n=x.bit_count()
    if n==0 or n>=3 or x==3:
        return x
    if n==2 or c3==4:
        return UP[x][1]
    if c3==5 and x in (1,2):
        return x|4
    if c3 in (5,6) and x in (1,2,4):
        return x|8
    return x

def moves(key, checked):
    if key[:2] != FIRST_PAIR:
        return self_moves(checked)
    return [intervention(x,key[-1]) for x in X]

def simulate(t, ids):
    keys=[KEYS[i] for i in ids]
    # The bird receives its two check results through the updated hypothesis set.
    acts=np.array([moves(k, prior_self(t,k)) for k in keys])
    for x in X:
        assert set(acts[:,x]) <= set(UP[x])
    v=np.broadcast_to(t,acts.shape)
    all_scores=[]
    for _ in range(5):
        by_move=np.column_stack([v[:,d].min(axis=1) for d in DN])
        v=np.take_along_axis(by_move,acts,axis=1)
        all_scores.append(v)
    return keys,all_scores

def infer(public_rows):
    marks=[r for r in public_rows if r[:3]==(START,1,0)]
    if len(marks)!=1:
        raise ValueError('expected one marker')
    return {(2,3,4):2,(2,3,7):3,(2,3,6):4,(2,3,5):5}[marks[0][3:]]

def main():
    public={d:[] for d in DEPTHS}
    special=0
    for t,ids in zip(T,LEGAL):
        keys,scores=simulate(t,ids)
        if any(k[:2]==FIRST_PAIR for k in keys):
            special+=1
            assert t==(0,)+(1,)*15
            print('type admitting pair',FIRST_PAIR,t,'legal keys',len(keys))
            for i,k in enumerate(keys[:4]):
                print(k,'values at start 7 over rounds 1..5', [int(v[i,START]) for v in scores])
        for d in DEPTHS:
            # argmin takes the first tied legal key in the original order.
            picked=scores[d-1].argmin(axis=0)
            public[d].extend((x,)+keys[picked[x]] for x in X)
    print('types admitting pair',special)
    assert special==1
    for d in DEPTHS:
        rows=public[d]
        Random(59).shuffle(rows)
        prediction=infer(rows)
        print('simulated depth',d,'n',len(rows),'marker', [r for r in rows if r[:3]==(START,1,0)],'inferred',prediction)
        assert prediction==d
    for i,j in combinations(DEPTHS,2):
        print('unmatched public rows',i,j,sum((Counter(public[i])-Counter(public[j])).values()))

if __name__=='__main__':
    main()
