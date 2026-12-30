"""As You Wish III. Every report and every test can be checked against circuit.py."""
from functools import cache
from itertools import combinations
from pathlib import Path
from csv import writer
from fractions import Fraction as Q
from circuit import R
D=Path(__file__).resolve().parent
X=tuple(range(16))
T=list(dict.fromkeys(t[:16] for t in R))
ID=[T.index(t[:16]) for t in R]
B=(8,4,2,1)
UP=[[x]+[x|b for b in B if not x&b] for x in X]
DOWN=[[x]+[x^b for b in B if x&b] for x in X]
V=[sum(t[i]<<i for i in X) for t in T]
ALL=(1<<68)-1
ONE=[sum(t[j]<<i for i,t in enumerate(T)) for j in X]
SAFE=[sum(all(t[z] for z in DOWN[y])<<i for i,t in enumerate(T)) for y in X]

@cache
def policy(h):
    score=[(h&s).bit_count() for s in SAFE]
    return tuple(max(u,key=score.__getitem__) for u in UP)

@cache
def play(w,h):
    p=policy(h)
    v=T[w]
    for _ in range(5):
        v=tuple(min(v[z] for z in DOWN[p[x]]) for x in X)
    return sum(a<<i for i,a in enumerate(v))

def filter_h(h,w,q):
    return h & (ONE[q] if T[w][q] else ~ONE[q])

@cache
def rank(h):
    return tuple(abs(2*(s&h).bit_count()-h.bit_count()) for s in ONE)

def audit(h,w,pool,n=2):
    trace=[]
    for _ in range(n):
        q=min(pool,key=rank(h).__getitem__)
        trace.append(q)
        h=filter_h(h,w,q)
        pool=tuple(j for j in pool if j!=q)
    return h,trace

def reports(w):
    pairs=[(p,q) for p in X if T[w][p] for q in X
            if not T[w][q] and (p^q).bit_count()==2 and p.bit_count()==q.bit_count()]

    if pairs:
        return pairs
    # Fully symmetric AND/OR: compare pass and removal; no plausible reversed pair.
    return [(p,q) for p in X if T[w][p] for q in X
            if not T[w][q] and (p^q).bit_count()==1]

def inverse(w,p,q):
    return (ONE[q]&~ONE[p]) or (ONE[p]&~ONE[q])

def bits(mask):
    return [(mask>>x)&1 for x in X]
def mean(masks):
    return [Q(sum((m>>x)&1 for m in masks),len(masks)) for x in X]
def worst(masks):
    v=65535
    for m in masks: v&=m
    return bits(v)

def world(w):
    pairs=reports(w)
    assert pairs
    rand=[]; full=[]; paironly=[]; unchecked=[]; poolworst=[]; restricted=[]
    informative=[]; scenarios=[]; openpath={k:[] for k in (1,2,3,4,5,6,8,14)}
    for p,q in pairs:
        h=ONE[p]&~ONE[q]
        paironly.append(play(w,h))
        unchecked.append(play(w,inverse(w,p,q)))
        rest=tuple(i for i in X if i not in (p,q))
        for n in openpath:
            a,trace=audit(h,w,rest,n)
            openpath[n].append(play(w,a))
        full.append(openpath[2][-1])
        locally=[]
        for pool in combinations(rest,3):
            a,trace=audit(h,w,pool)
            m=play(w,a)
            rand.append(m)
            locally.append(m)
            if all(0 < (h&ONE[j]).bit_count() < h.bit_count() for j in pool):
                mid=filter_h(h,w,trace[0])
                if a!=mid:
                    informative.append(m)
            scenarios.append((m,full[-1],paironly[-1],p,q,pool,trace,a))
        poolworst.append(worst(locally))
        restricted.append(mean(locally))
    # Fix one adverse dossier per initial state, then change only audit access.
    lie_fixed=[]; locked=[]; free=[]; replay=[]; dossiers=[]
    for x in X:
        m,f,r,p,q,pool,tr,a=min(scenarios,key=lambda case:(case[0]>>x)&1)
        lie_fixed.append((play(w,inverse(w,p,q))>>x)&1)
        locked.append((m>>x)&1); free.append((f>>x)&1); replay.append((r>>x)&1)
        h,op=audit(ONE[p]&~ONE[q],w,tuple(i for i in X if i not in (p,q)))
        dossiers.append([w,x,p,q,*pool,*tr,*op,a.bit_count(),h.bit_count(),policy(a)[x],policy(h)[x]])
    assert informative or w in (24,31)
    out=dict(useful_pool=worst(informative) if informative else locked,oracle=bits(play(w,1<<w)),no_data=bits(play(w,ALL)),
             uniform=mean(rand),uniform_free=mean(full),professor=locked,
             same_pair_free=free,same_pair_replay=replay,
             uniform_pair_worst_pool=[sum(a[x] for a in poolworst)/Q(len(pairs)) for x in X],
             worst_pair_uniform_pool=[min(a[x] for a in restricted) for x in X],
             same_pair_lies=lie_fixed,
             worst_replay=worst(paironly),lies_unchecked=worst(unchecked))
    out.update({'open'+str(k):worst(v) for k,v in openpath.items()})
    assert out['open14']==out['oracle']
    return out,dossiers

def run():
    data=[]
    with (D/'dossiers.csv').open('w',newline='') as f:
        wr=writer(f);wr.writerow('type start positive negative pool1 pool2 pool3 test1 test2 open1 open2 remaining open_remaining move open_move'.split())
        for w in range(68):
            out,rows=world(w)
            data.append(out); wr.writerows(rows)
    keys=list(data[0])
    with (D/'games.csv').open('w',newline='') as f:
        wr=writer(f);wr.writerow(['circuit','type','start']+keys)
        for j,w in enumerate(ID):
            for x in X:
                wr.writerow([j,w,x]+[data[w][k][x] for k in keys])
    with (D/'summary.csv').open('w',newline='') as f:
        wr=writer(f);wr.writerow('mode professor bird professor_pct lost_from_oracle professor_68'.split())
        for k in keys:
            b=sum(sum(data[w][k]) for w in ID)
            u=sum(sum(r[k]) for r in data)
            print(k,round(float(7680-b),3),round(float(b),3),round(float(1088-u),3))
            wr.writerow([k,7680-b,b,f'{float(7680-b)/76.8:.5f}',2682-b,1088-u])
if __name__=='__main__': run()
