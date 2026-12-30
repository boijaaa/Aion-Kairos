from common import *
from itertools import combinations
rows=[]
for pool in (False,True):
    good={(x,k):{i for i in X if value(x,ws,i)==ideal(x,ws)} for (x,k),ws in conflicts().items()}
    for size in range(17):
        n=0
        for menu in combinations(X,size):
            left=[(x,k) for (x,k),s in good.items() if not s.intersection(set(menu)|set(KEYS[k][2:] if pool else ()))]
            n+=int(not left)
            rows.append((int(pool),size,show(menu),len(left),sum(ideal(x,ws)-best(x,ws) for (x,k),ws in conflicts().items() if (x,k) not in left)))
            if not left:print(pool,menu)
        if n:break
save('05','allow_original size menu unresolved gain',rows)
