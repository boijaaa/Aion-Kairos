import csv
import numpy as np
from collections import Counter
from itertools import combinations
from hypotheses import T, X, KEYS, LEGAL, prior_self, DN, UP
from original import distance

def action(x,c3):
    if x==3 and c3<7: return x|4
    if x==5 and c3<6: return x|8
    if x==12 and c3<5: return x|2
    if x==6: return x|1
    if x==9: return x|4
    return x

def predict(rows):
    # Receives only six public columns of the intervened experiment.
    observed=[k for x,p,q,i,j,k in rows if (x,p,q)==(3,1,0)]
    if len(observed)!=1 or observed[0] not in (4,5,6,7):
        raise ValueError('unexpected public sample')
    return 9-observed[0]

def generate():
    actions=np.array([[action(x,c) for x in X] for c in X])
    assert all(actions[c,x] in UP[x] for c in X for x in X)
    out={d:[] for d in range(2,6)}
    witness=0
    for t,ids in zip(T,LEGAL):
        keys=[KEYS[i] for i in ids]
        # The inspections use the old rule, but the action ignores their answers.
        for key in keys:
            prior_self(t,key)
        c3=np.array([k[-1] for k in keys])
        # Compress the legal decisions by c3, the only key field affecting the move.
        v=np.broadcast_to(np.array(t),actions.shape)
        trace=[]
        for d in range(1,6):
            by_move=np.column_stack([v[:,a].min(axis=1) for a in DN])
            v=np.take_along_axis(by_move,actions,axis=1)
            trace.append(v[4:8,3].tolist())
            if d>=2:
                # All legal keys in their given order, first minimum for ties.
                chosen=np.argmin(v[c3,:],axis=0)
                out[d].extend((x,)+keys[i] for x,i in enumerate(chosen))
        if any(k[:2]==(1,0) for k in keys):
            witness+=1
            print('simulator check, possible table for pair (1,0):',t)
            print('first four keys:',keys[:4])
            print('min outputs from 3 for each horizon 1 to 5:', trace)
    print('number of tables admitting pair (1,0):',witness)
    return out

if __name__ == '__main__':
    out=generate()
    for d,rows in out.items():
        rows.sort()
        with open(f'new_{d}.csv','w',newline='') as f:
            writer=csv.writer(f)
            writer.writerow(['start','p','q','c1','c2','c3'])
            writer.writerows(rows)
        with open(f'new_{d}.csv') as f:
            reader=csv.reader(f)
            next(reader)
            public=[tuple(map(int,r)) for r in reader]
        prediction=predict(public)
        print('simulated depth',d,'observations',len(public),'public witness',
              [r for r in public if r[:3]==(3,1,0)],'predicted',prediction)
        assert prediction==d
    for d,e in combinations(out,2):
        print('distance',d,e,distance(Counter(out[d]),Counter(out[e])))
