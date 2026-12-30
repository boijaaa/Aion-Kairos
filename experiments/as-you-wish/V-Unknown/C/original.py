import csv
from collections import Counter
from itertools import combinations
from hypotheses import T, X, KEYS, choices

def distance(a, b):
    assert a.total() == b.total()
    return (a-b).total()

if __name__ == "__main__":
    with open("public.csv") as f:
        reader=csv.reader(f)
        next(reader)
        public=Counter(tuple(map(int,r)) for r in reader)
    data={k:Counter() for k in range(2,6)}
    for w in range(len(T)):
        policies=choices(w)
        for d,obs in data.items():
            ids=policies[(f'min{d}', 'down', 'first')]
            obs.update((x,)+KEYS[ids[x]] for x in X)
    for d,obs in data.items():
        print('depth',d,'rows',obs.total(),'distinct',len(obs),'distance to public',distance(public,obs))
    for d,e in combinations(data,2):
        print(d,e,distance(data[d],data[e]))
