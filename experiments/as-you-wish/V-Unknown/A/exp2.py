from collections import Counter
from hypotheses import T,LEGAL,KEYS
from exp1 import read_public
q=0
for t,ids in zip(T,LEGAL):
    n=sum(KEYS[k][1]==q for k in ids)
    if n:
        print('truth table, q=0 count, all legal', ''.join(map(str,t)),n,len(ids))
        print('first four keys', [KEYS[i] for i in ids[:4]])
a=Counter()
for (x,p,neg,*pool),m in read_public().items():
    if neg==q: a[x]+=m
print('observed q=0 counts by start',sorted(a.items()))
