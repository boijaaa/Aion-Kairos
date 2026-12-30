from common import *
from itertools import combinations
rows=[]
for (x,k),ws in conflicts().items():
    pool=KEYS[k][2:]
    for m in range(4):
        for q in combinations(pool,m):
            gain=joint(x,ws,q)-best(x,ws)
            rem=[h for h in pieces(ws,q).values() if best(x,h)<ideal(x,h)]
            rows.append((x,k,m,show(q),gain,'|'.join(show(h) for h in rem)))
            if m==3:print(rows[-1])
save('04','start key count queries gain unresolved_worlds',rows)
print([sum(max(r[4] for r in rows if r[:3]==(x,k,m)) for x,k in conflicts()) for m in range(4)])
