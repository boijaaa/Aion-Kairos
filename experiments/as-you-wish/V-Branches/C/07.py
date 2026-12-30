from common import *
from itertools import product,combinations
from fractions import Fraction as Q
rows=[]
for (x,k),ws in conflicts().items():
    lines={}
    for i in X:
        for a,b in product(UP[x],repeat=2):
            def score(flip):
                return sum(C[w]*int(SAFE[w,(a,b)[T[w][i]^flip]]) for w in ws)-best(x,ws)
            intercept=score(0)
            lines.setdefault((intercept,score(1)-intercept),(i,a,b))
    borders={Q(0),Q(1,2)}
    for (a,b),(c,d) in combinations(lines,2):
        if b!=d and 0<Q(c-a,b-d)<Q(1,2):
            borders.add(Q(c-a,b-d))
    segments=[]
    for l,r in zip(sorted(borders),sorted(borders)[1:]):
        a,b=max(lines,key=lambda f:f[0]+f[1]*(l+r)/2)
        if segments and segments[-1][2:]==[a,b]:
            segments[-1][1]=r
        else:segments.append([l,r,a,b])
    for l,r,a,b in segments:
        rows.append((x,k,str(l),str(r),a,b,*lines[a,b]))
        print(rows[-1])
save('07','start key lower upper intercept slope query move_if_0 move_if_1',rows)
