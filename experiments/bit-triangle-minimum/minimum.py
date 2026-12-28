"""Solve the three-row problem. Python >=3.10, no external packages."""
from math import comb
from argparse import ArgumentParser
import json

# 0 denotes unanimity, 1,2,3 the minority row A,B,C.
# Flipping row r in a column transfers its type i to i XOR r.
NAMES = "·ABC"
TYPES = {"000":0,"111":0,"100":1,"011":1,"010":2,"101":2,"001":3,"110":3}


def inspect(rows):
    if len(rows) != 3 or len({len(x) for x in rows}) != 1:
        raise ValueError("Three equal-width rows are required.")
    if len(rows[0]) < 3 or any(set(x)-set("01") for x in rows):
        raise ValueError("Provide binary strings of width >= 3.")
    cols = [TYPES["".join(c)] for c in zip(*rows)]
    return cols, tuple(cols.count(i) for i in range(4))


def distances(rows):
    a,b,c = rows
    return tuple(sum(x!=y for x,y in zip(r,t)) for r,t in ((a,b),(b,c),(c,a)))


def goal(n,k):
    return n-3*k,k,k,k


def cost(h,k):
    return sum(max(0,a-b) for a,b in zip(h,goal(sum(h),k)))


def opt(h):
    """Return (minimum distance, all optimal half-side lengths k)."""
    n = sum(h)
    if min(h)<0 or n<3:
        raise ValueError("Invalid histogram or width <3.")
    s = n-h[0]
    lo, hi = max(1,s//3), min(n//3,max(1,(s+2)//3))
    pairs = [(cost(h,k),k) for k in sorted({lo,hi})]
    best = min(pairs)[0]
    return best,tuple(k for d,k in pairs if d==best)


def count(h,k):
    """Number of ordered output matrices closest for this k. Orders of flips are ignored."""
    ways = 1
    holes = 0
    for a,b in zip(h,goal(sum(h),k)):
        if a>b:
            ways *= comb(a,b)
        elif a<b:
            holes += b-a
            ways *= comb(holes,b-a)
    return ways


def construct(rows,k=None):
    """Return one certificate. Each entry uses a 1-based column number from the left."""
    cols,h = inspect(rows)
    if k is None:
        k = opt(h)[1][0]
    n = len(cols)
    if k<1 or 3*k>n:
        raise ValueError("Unattainable side length.")
    g = goal(n,k)
    dest = [i for i in range(4) for _ in range(g[i]-h[i])]
    excess = [a-b for a,b in zip(h,g)]
    out = list(map(list,rows))
    moves = []
    for j in reversed(range(n)):
        i = cols[j]
        if excess[i] <= 0:
            continue
        excess[i] -= 1
        r = i ^ dest.pop()
        out[r-1][j] = str(1-int(out[r-1][j]))
        moves.append((NAMES[r],j+1))
    y = tuple("".join(x) for x in out)
    assert distances(y) == (2*k,)*3 and len(moves)==cost(h,k) and not dest
    return y,moves


def restricted(h,allow):
    """Minimum flips allowing a nonempty subset of rows. None if impossible.
    Fixed k: single row = two disjoint edges. Two rows = square.
    The missing diagonal pairs have distance two instead of one.
    """
    usable = {NAMES.index(r) for r in allow}
    if not usable or 0 in usable:
        raise ValueError("Expected a nonempty subset of ABC.")
    if len(usable)==3:
        return opt(h)[0]
    n = sum(h)
    if len(usable)==1:
        r = next(iter(usable))
        # The distance between the untouched rows has to equal 2k.
        pair = n-h[0]-h[r]
        if pair==0 or pair%2 or 3*(pair//2)>n:
            return None
        return cost(h,pair//2)
    r, = {1,2,3}-usable
    values = []
    for k in range(1,n//3+1):
        delta = [a-b for a,b in zip(h,goal(n,k))]
        d = sum(max(0,x) for x in delta)
        extra = max(0,max(delta[i]-delta[i^r]-d for i in range(4)))
        values.append(d+extra)
    return min(values)


def describe(rows):
    _,h = inspect(rows)
    d,ks = opt(h)
    return dict(rows=rows,distances_AB_BC_CA=distances(rows),column_counts_U_A_B_C=h,
                minimum=d,nearest_outputs=sum(count(h,k) for k in ks),
                minimum_by_allowed_rows={m:restricted(h,m) for m in ('A','B','C','AB','AC','BC','ABC')},
                examples=[dict(side=2*k,after=y,flips=moves) for k in ks
                          for y,moves in [construct(rows,k)]])


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument("rows",nargs=3)
    print(json.dumps(describe(p.parse_args().rows),indent=2))
