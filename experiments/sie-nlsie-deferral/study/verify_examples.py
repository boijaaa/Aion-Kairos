"""Check representative algorithms, not a language-model score."""
from fractions import Fraction
from itertools import product
from collections import Counter

def records():
    # Two independent flips. 4 joint two-bit results plus inability.
    def shift(t,a,b):
        return tuple(t[2*(i^a)+(j^b)] for i,j in product(range(2),repeat=2))
    def key(t):
        return min(shift(t,a,b) for a,b in product(range(2),repeat=2))
    tables=list(product(range(5),repeat=4))
    counts=Counter(map(key,tables))
    assert len(counts)==175
    for t in tables:
        orbit={shift(t,a,b) for a,b in product(range(2),repeat=2)}
        assert counts[key(t)]==len(orbit) and all(key(u)==key(t) for u in orbit)
    f=(1,2,2,1)
    assert f!=shift(f,1,0) and key(f)==key(shift(f,1,0))
    possibilities=set(frozenset(t) for t in tables)
    assert len(possibilities)==30
    # The value sets agree, but changing just the right hand side has a different effect.
    u=(1,1,2,2)
    v=(1,2,2,1)
    assert set(u)==set(v) and key(u)!=key(v)
    assert u==shift(u,0,1) and v!=shift(v,0,1)
    # u14/r3 flips the entries of the concrete example, yet preserves inequality.
    for g,h in product(range(2),repeat=2):
        true=tuple(((a^g)^(b^g)^(c^g))^h for a,b,c in ((0,0,1),(1,1,0)))
        assert true==(1^g^h,g^h) and true!=(g^h,1^g^h)
    return len(tables),len(counts),len(possibilities)
def rooms():
    # Two rooms, two colors; compare full path expansion with reachable-set update.
    count=0
    subsets=[{j for j in range(2) if (i>>j)&1} for i in range(4)]
    words=[w for l in range(5) for w in product(range(2),repeat=l)]
    for edges in product(subsets,repeat=4):
        for start in subsets:
            for w in words:
                paths=[(x,) for x in start]
                current=start
                for c in w:
                    paths=[p+(v,) for p in paths for v in edges[2*c+p[-1]]]
                    current=set().union(*(edges[2*c+u] for u in current))
                for end in subsets:
                    assert any(p[-1] in end for p in paths)==bool(current & end)
                    count+=1
    return count

def scale():
    # Two items and three stores. A store that has both items fixes the
    # ratio of item multipliers. Independent exact test for the forest code.
    def direct(x,y):
        ratios=set()
        for k in range(3):
            if x[k] and x[3+k]:
                ratios.add(Fraction(y[k]*x[3+k],x[k]*y[3+k]))
        return len(ratios)<=1
    def signature(x):
        edges=[(k//3,k%3+2,Fraction(t)) for k,t in enumerate(x) if t]
        known={}
        for v in range(5):
            if v in known: continue
            known[v]=Fraction(1)
            stack=[v]
            while stack:
                u=stack.pop()
                for a,b,t in edges:
                    if u not in (a,b): continue
                    w=b if a==u else a
                    if w not in known:
                        known[w]=1/(t*known[u])
                        stack.append(w)
        return tuple(t*known[a]*known[b] for a,b,t in edges)
    count=0
    for mask in product(range(2),repeat=6):
        keys={x:signature(x) for x in product(*[(1,2) if b else (0,) for b in mask])}
        for x,c in keys.items():
            for y,d in keys.items():
                assert (c==d)==direct(x,y)
                count+=1
    return count
if __name__=="__main__":
    if not __debug__: raise SystemExit('Enable assertions.')
    print('tables,orbits,possible-value sets =',records())
    print('book pairs =',scale())
    print('route tests =',rooms())
