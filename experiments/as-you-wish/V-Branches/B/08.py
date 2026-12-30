from fix import *
from collections import Counter
A=np.stack([out[:,0] for out in trials([((3,3),(11,11))])],axis=1)
np.save('08.npy',A)
hist=[Counter((x,int(row[x])) for row in panel for x in X) for panel in A]
rows=[]
for i,j in combinations(range(5),2):
    p,q=hist[i],hist[j]
    d=sum((p-q).values())
    rows.append([i+1,j+1,(A[i]!=A[j]).sum(),d,d/A[i].size,
                 sum(p[k] for k in p.keys()-q.keys()),sum(q[k] for k in q.keys()-p.keys())])
report('08','h1 h2 paired_changed half_L1 total_variation exclusive_1 exclusive_2',rows)
