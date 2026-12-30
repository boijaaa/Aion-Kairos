from collections import Counter
import csv
from probe import DEPTHS, T, LEGAL, X, simulate, infer
from hypotheses import ROOT

def read():
    with (ROOT / 'batch.csv').open(newline='') as f:
        source=csv.reader(f)
        assert next(source)==['start','p','q','c1','c2','c3']
        return [tuple(map(int,r)) for r in source]

def predictions():
    expected={d:Counter() for d in DEPTHS}
    for t,ids in zip(T,LEGAL):
        keys,scores=simulate(t,ids)
        for d in DEPTHS:
            pick=scores[d-1].argmin(axis=0)
            expected[d].update((x,)+keys[pick[x]] for x in X)
    return expected

def main():
    rows=read()
    print('n',len(rows),'start counts',sorted(Counter(r[0] for r in rows).items()))
    print('selected row', [r for r in rows if r[:3]==(7,1,0)])
    try:
        print('marker only',infer(rows))
    except (KeyError,ValueError) as exc:
        print('marker invalid',exc)
    data=Counter(rows)
    expected=predictions()
    for d,sim in expected.items():
        extra=data-sim
        missing=sim-data
        print('depth',d,'matched',sum((data&sim).values()),'observed only',sum(extra.values()),'predicted only',sum(missing.values()))
        print('observed only',sorted(extra.items()))
        print('predicted only',sorted(missing.items()))
    print('exact matches',[d for d,sim in expected.items() if data==sim])

if __name__=='__main__':
    main()
