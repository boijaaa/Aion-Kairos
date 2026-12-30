"""Fresh recomputation of key results with an independent set-based simulator."""
import csv
from pathlib import Path
from itertools import combinations, permutations
from functools import cache
from collections import Counter,defaultdict
from circuit import R
D=Path(__file__).resolve().parent
def rows(name):
    with (D/name).open() as f:return list(csv.DictReader(f))
U=list(dict.fromkeys(v[:16] for v in R))
N=Counter(v[:16] for v in R)
X=range(16)
up={x:sorted([y for y in X if y|x==y and (x^y).bit_count()<=1],key=lambda y:(y!=x,-y)) for x in X}
dn={x:[y for y in X if y|x==x and (x^y).bit_count()<=1] for x in X}
@cache
def plans(h):
    s={y:sum(min(t[z] for z in dn[y]) for t in h) for y in X}
    return tuple(max(up[x],key=s.get) for x in X)
@cache
def balance(h):
    return [sum(t[j] for t in h)*sum(1-t[j] for t in h) for j in X]
@cache
def play(t,h):
    p=plans(h)
    bad={i for i in X if not t[i]}
    trace=[]
    for _ in range(5):
        bad={i for i in X if any(j in bad for j in dn[p[i]])}
        trace.append(bad)
    return trace
def teacher(t):
    origins={(i,j) for x in X for i in dn[x] for j in dn[x] if i!=x and j!=x and t[i]>t[j]}
    if not origins:origins={(x,j) for x in X for j in dn[x] if t[x]>t[j]}
    picks=[[None]*16 for _ in range(5)]
    first=None
    for p,q in sorted(origins):
        h0=tuple(u for u in U if u[p]>u[q])
        for pool in combinations([i for i in X if i!=p and i!=q],3):
            key=(p,q,*pool)
            if first is None:first=key
            remain=set(pool);h=h0
            for _ in range(2):
                a=max(sorted(remain),key=balance(h).__getitem__)
                remain.remove(a);h=tuple(u for u in h if u[a]==t[a])
            for j,bad in enumerate(play(t,h)):
                for x in bad:
                    if picks[j][x] is None:picks[j][x]=key
    return [[k or first for k in r] for r in picks]

def main():
    cards=rows('dossiers.csv')
    deck=[tuple(int(r[i]) for i in ('positive','negative','pool1','pool2','pool3')) for r in cards]
    truth=defaultdict(list);short=defaultdict(list)
    hits=0
    for w,t in enumerate(U):
        pred=teacher(t)
        for x in X:
            k=deck[w*16+x]
            assert all(r[x]==k for r in pred[1:])
            hits+=N[t]*(pred[0][x]==k)
            truth[x,k].append(t);short[x,pred[0][x]].append(t)
    assert hits==7334
    for mapping in [truth,short]:
        wins=mistakes=0
        for (x,k),tests in truth.items():
            h=mapping[x,k] or [v for v in U if v[k[0]]>v[k[1]]]
            def score(y):return sum(N[v]*min(v[z] for z in dn[y]) for v in h)
            y=max(up[x],key=score)
            for t in tests:
                wins+=N[t]*min(t[z] for z in dn[y])
                mistakes+=N[t]*sum(i not in k and all(u[i]!=t[i] for u in h) for i in X)
        print('bird, wrong missing outputs',wins,mistakes)
        assert (wins,mistakes)==((2667,0) if mapping is truth else (2655,36))
    for fold in range(13):
        s={int(r['id']):float(r['log_likelihood']) for r in rows('train_scores.csv') if int(r['family'])==fold}
        assert len(s)==70
        assert {j for j in s if s[j]==max(s.values())}=={36,40,44,48}
        assert max((v,j) for j,v in s.items() if j not in (36,40,44,48))[1]==32
    print('Checked 68 tables x 16 inputs, 5 horizons and 13 score rankings')
if __name__=='__main__':main()
