"""Independent finite-set audit. No calls to sources.py."""
from circuit import R
from functools import cache
from itertools import combinations
from csv import DictReader
from pathlib import Path
from fractions import Fraction
root=Path(__file__).resolve().parent
tables=list(dict.fromkeys(t[:16] for t in R))
X=range(16)
drop={i:tuple(y for y in X if y&i==y and (i-y).bit_count()<=1) for i in X}
rise={i:sorted((y for y in X if i in drop[y]),key=lambda y:(y!=i,-y)) for i in X}
@cache
def score(h):
    return [sum(all(t[j] for j in drop[y]) for t in h) for y in X]
@cache
def wins(t,h):
    s=score(h)
    p=[max(rise[x],key=lambda y:s[y]) for x in X]
    bad={x for x in X if t[x]==0}
    for _ in range(5):
        bad={x for x in X if bad.intersection(drop[p[x]])}
    return frozenset(X)-bad
@cache
def quality(h):
    return [sum(t[i] for t in h)*(len(h)-sum(t[i] for t in h)) for i in X]
@cache
def query(h,i,b):
    return tuple(t for t in h if t[i]==b)
def add(t,h,qs):
    i=max(qs,key=lambda j:quality(h)[j])
    return query(h,i,t[i]),[q for q in qs if q!=i]
def read(name):
    with (root/name).open() as f:return list(DictReader(f))
games=read('games.csv')
assert len(games)==7680
bytype={}
for j,g in enumerate(games):
    c,x=divmod(j,16)
    w=int(g['type'])
    assert tables[w]==R[c][:16] and int(g['start'])==x and int(g['circuit'])==c
    v=list(g.values())[3:]
    assert bytype.setdefault((w,x),v)==v
cols=list(games[0])[3:]
dossiers=read('dossiers.csv')
assert len(dossiers)==1088
total=0
for w,t in enumerate(tables):
    pairs={(a,b) for y in X for a in drop[y] for b in drop[y] if t[a] and not t[b] and a!=y and b!=y}
    if not pairs:
        assert w in (24,31)
        pairs={(y,b) for y in X for b in drop[y] if t[y] and not t[b]}
    out={m:set(X) for m in ('professor','open1','open2','open3','worst_replay','useful_pool')}
    out['oracle']=wins(t,(t,))
    useful=0
    for a,b in pairs:
        h=tuple(r for r in tables if r[a] and not r[b])
        out['worst_replay'] &= wins(t,h)
        left=[i for i in X if i not in (a,b)]
        l,u=h,left
        for n in (1,2,3):
            l,u=add(t,l,u)
            out['open'+str(n)] &= wins(t,l)
        for pool in combinations(left,3):
            total+=1
            l,u=add(t,h,pool)
            m,_=add(t,l,u)
            out['professor'] &= wins(t,m)
            if len(m)<len(l) and all(quality(h)[i]>0 for i in pool):
                out['useful_pool'] &= wins(t,m)
                useful+=1
    if not useful:
        assert w in (24,31)
        out['useful_pool']=out['professor']
    for x in X:
        row=dict(zip(cols,bytype[w,x]))
        for name,win in out.items():
            assert int(row[name])==(x in win),(w,x,name)
        d={k:int(v) for k,v in dossiers[16*w+x].items()}
        a,b=d['positive'],d['negative']
        assert (a,b) in pairs
        h=tuple(r for r in tables if r[a] and not r[b])
        assert int(row['same_pair_replay'])==(x in wins(t,h))
        for key,qs in [('professor',[d['pool'+str(i)] for i in (1,2,3)]),('same_pair_free',[i for i in X if i not in (a,b)])]:
            l,u=add(t,h,qs)
            m,_=add(t,l,u)
            assert int(row[key])==(x in wins(t,m))
for r in read('summary.csv'):
    b=sum(Fraction(g[r['mode']]) for g in games)
    assert b==Fraction(r['bird']) and 7680-b==Fraction(r['professor'])
print('OK',total,'evidence sets;',len(games),'games;',len(dossiers),'type-state dossiers')
