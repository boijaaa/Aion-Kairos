"""Separate check by grouping observations and simulating restores over five rounds."""
from collections import defaultdict,Counter
from csv import DictReader
from pathlib import Path
from circuit import R

D=Path(__file__).resolve().parent
def read(name):
    with (D/name).open() as f:return list(DictReader(f))
tables=list(dict.fromkeys(t[:16] for t in R))
freq=Counter(t[:16] for t in R)
def up(x):
    return [y for y in range(16) if x|y==y and (x^y).bit_count()<=1]
def down(x):
    return [y for y in range(16) if y|x==x and (x^y).bit_count()<=1]
def survives(t,y):return min(t[z] for z in down(y))
def restore(t,y):
    frontier={y}
    for _ in range(5):
        frontier={v for z in frontier for v in down(y) if y in up(z)}
        assert set(down(y))==frontier
    return all(t[z] for z in frontier)
def key(r):
    return tuple(int(r[k]) for k in ('start','p','q','c1','c2','c3'))

def main():
    public=defaultdict(list)
    for r in read('dossiers.csv'):
        k=tuple(int(r[j]) for j in ('start','positive','negative','pool1','pool2','pool3'))
        public[k].append(int(r['type']))
    gaps=[]
    for k,ws in public.items():
        x=k[0]
        oracle=sum(freq[tables[w]]*max(survives(tables[w],y) for y in up(x)) for w in ws)
        cap=max(sum(freq[tables[w]]*survives(tables[w],y) for w in ws) for y in up(x))
        gaps.append((oracle,cap))
    assert (len(gaps),sum(a for a,b in gaps),sum(b for a,b in gaps),sum(a>b for a,b in gaps))==(385,2682,2667,5)
    trials=read('trials.csv')
    certain=full=0
    for r in trials:
        if (r['setting'],r['model'])!=('strict','exact'):continue
        group=public[key(r)]
        assert int(r['table']) in group and len(group)==int(r['hypotheses'])
        pattern=''
        for i in range(16):
            vals=set(tables[w][i] for w in group)
            pattern+=('-' if i in key(r)[1:] else '?' if len(vals)>1 else str(vals.pop()))
        assert pattern==r['omitted']
        certain+=sum(c in '01' for c in pattern)*int(r['copies'])
        full+=int(r['copies'])*(len(group)==1)
    assert (certain,full)==(57538,1507)
    totals=Counter()
    for r in read('targets.csv'):
        w,x,y=map(int,(r['table'],r['start'],r['target']))
        h=int(r['mask'])
        if r['mode']=='exact':assert h==sum(1<<j for j in public[key(r)])
        def value(z):
            return sum(freq[t]*survives(t,z) for j,t in enumerate(tables) if h>>j&1)
        assert y in up(x) and value(y)==max(map(value,up(x)))
        assert restore(tables[w],y)==int(r['win'])
        totals[r['mode']]+=int(r['win'])*freq[tables[w]]
    assert totals=={r['mode']:int(r['bird']) for r in read('limits.csv')}
    print(len(public),'groups;',certain,'certain bits;',full,'unique;',dict(totals))
if __name__=='__main__':main()
