"""Independent B-side computation. Budget = off-menu moves per game."""
from fractions import Fraction as Q
from functools import cache
from itertools import combinations
from pathlib import Path
from csv import DictReader,writer
from circuit import R
ROOT=Path(__file__).resolve().parent
@cache
def calc(t,n,budget,mode):
    if not n:
        return tuple(Q(1-v) for v in t)
    def respond(y,k):
        a=calc(t,n-1,k,mode)
        return max(a[z] for z in range(16) if z|y==y and (z^y).bit_count()<=1)
    out=[]
    for x in range(16):
        moves=[y for y in range(16) if y&x==x and (x^y).bit_count()==1]
        skip=respond(x,budget)
        if not moves:
            out.append(skip)
            continue
        scores=sorted(respond(y,budget) for y in moves)
        k=min(len(moves),3 if mode in ('C','R3') else 2)
        if mode=='A':
            v=min(skip,scores[0])
        elif mode in ('B','C','D'):
            v=scores[-k]
            if mode=='D': v=min(skip,v)
        elif mode in ('R2','R3','RD'):
            opt=[min(s) for s in combinations(scores,k)]
            if mode=='RD': opt=[min(skip,a) for a in opt]
            v=sum(opt)/len(opt)
        else:
            options=[]
            for pair in combinations(moves,k):
                base=min([skip]+[respond(y,budget) for y in pair])
                off=[min(base,respond(y,budget-1)) for y in moves if y not in pair and budget]
                val=base if not off else (sum(off)/len(off) if mode.endswith('1') else min(off))
                options.append((base,val))
            v=max(a[1] for a in options)
            if mode.startswith('E'):
                best=max(options)[0]
                tie=[a for b,a in options if b==best]
                v=sum(tie)/len(tie)
        out.append(v)
    return tuple(out)

if __name__=='__main__':
    tables=[r[:16] for r in R]
    with (ROOT/'games.csv').open() as f:
        rows=list(DictReader(f))
    assert len(rows)==7680
    for j,row in enumerate(rows):
        i,x=divmod(j,16)
        assert (int(row['circuit']),int(row['initial'],2))==(i,x)
        for m,p in list(row.items())[2:]:
            assert calc(tables[i],5,1 if m.endswith('once') else 5,m)[x]==Q(p),(j,m)
    with (ROOT/'budget.csv').open('w',newline='') as f:
        w=writer(f)
        w.writerow(['rounds','budget','E_wins_professor','F_wins_professor'])
        for n in range(1,6):
            for k in range(n+1):
                e,f=([v for t in tables for v in calc(t,n,k,m)] for m in ('E','F'))
                assert e==f
                w.writerow([n,k,sum(e),sum(f)])
    print('Checked',len(rows)*13,'values')
