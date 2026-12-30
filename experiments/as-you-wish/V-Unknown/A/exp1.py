import csv
from itertools import combinations
from collections import Counter
from hypotheses import generate, KEYS, X, ROOT

def read_public():
    with (ROOT/'public.csv').open() as f:
        a=csv.reader(f)
        next(a)
        return Counter(tuple(map(int,row)) for row in a)

def hist(a):
    return Counter((x,)+KEYS[m] for row in a for x,m in enumerate(row))

if __name__=='__main__':
    names,values=generate()
    ds=range(2,6)
    pred={d:values[names.index((f'min{d}','down','first'))] for d in ds}
    obs=read_public()
    dist=lambda c,b: sum((c-b).values())
    print('public total, distinct',sum(obs.values()),len(obs))
    for d in ds:
        print('depth, unmatched records',d,dist(obs,hist(pred[d])))
    for i,j in combinations(ds,2):
        print('pair, different simulated choices, unmatched records',i,j,int((pred[i]!=pred[j]).sum()),dist(hist(pred[i]),hist(pred[j])))
