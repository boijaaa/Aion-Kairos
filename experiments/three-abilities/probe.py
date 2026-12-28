from circuit import R
import numpy as np,csv
A=np.array(R)
rows=[]
for j in range(480):
 s=np.where((A[:,:32]==A[j,:32]).all(axis=1))[0]
 q=[]
 safe=None
 while True:
  f,g=A[s,32:48],A[s,48:]
  # all possible circuits admit the same gate choice for each feasible input
  if safe is None and np.all((f.min(0)|g.min(0))==A[j,16:32]):
   safe=len(q)
   assert np.array_equal(np.where(f.min(0),A[j,32:48],A[j,48:]),A[j,16:32])
  c=A[s,32:].sum(0)
  balance=np.minimum(c,len(s)-c)
  if not balance.max():break
  u=32+int(balance.argmax())
  s=s[A[s,u]==A[j,u]]
  q.append(u)
 assert safe is not None and (A[s]==A[j]).all()
 rows.append([j,safe,len(q),len(s),int(j==s[0]),' '.join(map(str,q))])
with open('probe.csv','w',newline='') as out:
 w=csv.writer(out);w.writerow('id safe_at exact_at remaining id_hit questions'.split());w.writerows(rows)
a=np.array([r[:5] for r in rows])
print(a.mean(0),a.max(0),a.sum(0),sum(a[:,3]==1))
print(np.bincount(a[:,1]),np.bincount(a[:,2]))
print(A[[2,4]][:,[4,20,36,52]])
