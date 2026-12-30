"""Aion-Kairos / As You Wish II. Python 3.10+, standard library."""
from fractions import Fraction as Q
from itertools import combinations
from functools import cache
from pathlib import Path
from csv import writer
from circuit import R

ROOT=Path(__file__).resolve().parent
MODES='A B C D E F R2 R3 RD E1 F1 Eonce Fonce'.split()
BITS=(8,4,2,1)
def avg(seq):
    return sum(seq)/len(seq)

@cache
def step(mode,values,x,spent=None):
    # A legal move is a distinct 0->1 change. B responds after seeing it.
    def reply(y):
        return min(values[y & ~b] for b in (0,)+BITS)
    stay=reply(x)
    moves=[b for b in BITS if not x&b]
    if not moves:
        return stay
    score={b:reply(x|b) for b in moves}
    if mode=='A':
        return max(stay,*score.values())
    n=3 if mode in ('C','R3') else 2
    options=[]
    for menu in combinations(moves,min(n,len(moves))):
        base=max(score[b] for b in menu)
        if mode not in ('B','C','R2','R3'):
            base=max(base,stay)
        extra=[max(base,score[b]) for b in moves if b not in menu]
        v=base
        if spent is not None:
            # Saving the token leaves the player in the unspent state.
            for b in moves:
                if b not in menu:
                    v=max(v,min(spent[(x|b)&~j] for j in (0,)+BITS))
        if extra and mode in ('E','F'):
            v=max(extra)
        if extra and mode in ('E1','F1'):
            v=avg(extra)
        options.append((base,v))
    if mode.startswith('R'):
        return avg([v for _,v in options])
    if mode.startswith('E'):
        # Does not anticipate the extra candidate this turn. Future play is valued normally.
        low=min(a for a,_ in options)
        return avg([v for a,v in options if a==low])
    return min(v for _,v in options)

@cache
def solve(mode,table,n):
    if not n:
        return tuple(map(Q,table))
    v=solve(mode,table,n-1)
    spent=solve('D',table,n-1) if mode in ('Eonce','Fonce') else None
    return tuple(step(mode,v,x,spent) for x in range(16))

def run():
    tables=[r[:16] for r in R]
    unique=list(dict.fromkeys(tables))
    with (ROOT/'summary.csv').open('w',newline='') as f, (ROOT/'games.csv').open('w',newline='') as g:
        s=writer(f); raw=writer(g)
        s.writerow(['rounds','condition','B_wins','B_pct','B_gain','B_loss','B_wins_68'])
        raw.writerow(['circuit','initial']+MODES)
        for n in range(1,6):
            bymode={}
            for m in MODES:
                vals=[1-b for t in tables for b in solve(m,t,n)]
                bymode[m]=vals
                gain=sum(max(0,v-a) for v,a in zip(vals,bymode['A']))
                loss=sum(max(0,a-v) for v,a in zip(vals,bymode['A']))
                u=sum(1-b for t in unique for b in solve(m,t,n))
                s.writerow([n,m,sum(vals),f'{float(sum(vals)/len(vals))*100:.5f}',gain,loss,u])
            assert bymode['E']==bymode['F']==bymode['A']
        for k,row in enumerate(zip(*bymode.values())):
            raw.writerow([k//16,format(k%16,'04b'),*row])
if __name__=='__main__':
    run()
