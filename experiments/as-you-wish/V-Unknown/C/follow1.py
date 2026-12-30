import csv
from collections import Counter
from changed import predict
from original import distance

def load(name):
    with open(name) as f:
        reader=csv.reader(f)
        assert next(reader)==['start','p','q','c1','c2','c3']
        return [tuple(map(int,row)) for row in reader]

if __name__ == '__main__':
    rows=load('batch.csv')
    print('rows',len(rows),'counts',sorted(Counter(r[0] for r in rows).items()))
    print('witness',[r for r in rows if r[:3]==(3,1,0)])
    try: print('single row prediction',predict(rows))
    except ValueError as exc: print(exc)
    obs=Counter(rows)
    sim={d:Counter(load(f'new_{d}.csv')) for d in range(2,6)}
    for d,ref in sim.items():
        subset=Counter()
        for key,n in (obs-ref).items():
            subset[key[0]]+=n
        print('depth',d,'distance',distance(obs,ref),'by start',sorted(subset.items()))
    best=min(sim,key=lambda d:distance(obs,sim[d]))
    print('closest',best)
    print('unexpected',sorted((obs-sim[best]).items()))
    print('missing',sorted((sim[best]-obs).items()))
