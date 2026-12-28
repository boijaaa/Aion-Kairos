from circuit import R,gates,product
import numpy as np, csv
from sklearn.ensemble import ExtraTreesRegressor
A=np.array(R)
N=len(A)
X=A[:,:32]
F,G=A[:,32:48],A[:,48:]
for j in range(N):
 for i,x in enumerate(product(range(2),repeat=4)):
  assert [gates(j,x,k)^gates(j,x,0) for k in (1,2)]==[F[j,i],G[j,i]]
order=np.random.default_rng(73).permutation(60)
logs=[]
def score(mode,b,j,q,p,guess=-1,n=0):
 f,g=p[32:48],p[48:]
 take=(g>f).astype(int)
 hit=np.where(take,G[j],F[j])
 pred=(p>=.5).astype(int)
 assert hit.sum()<=X[j,16:].sum()
 logs.append([mode,b,j,' '.join(map(str,q)),guess,n,int(j==guess),int(np.array_equal(pred[:32],X[j])),int(np.array_equal(pred,A[j])),int((pred[32:]==A[j,32:]).sum()),int(hit.sum()),int(X[j,16:].sum()),' '.join(map(str,take+1))])
# uniform prior over 480 hypotheses, diagnostic questions by balanced splitting
def choose(s,remaining):
 counts=X[s].sum(axis=0)
 return max(sorted(remaining),key=lambda i:min(counts[i],len(s)-counts[i]))
fixed=[]
for _ in range(32):
 # precompute a nonadaptive schedule by maximizing separated pairs
 _,ids=np.unique(X[:,fixed],axis=0,return_inverse=True) if fixed else (None,np.zeros(N,int))
 def gain(i):
  a=np.bincount(ids.ravel(),weights=X[:,i])
  return a@(np.bincount(ids.ravel())-a)
 fixed.append(max(sorted(set(range(32))-set(fixed)),key=gain))
for b in (8,16,32):
 q=fixed[:b]
 for test in np.array_split(order,5):
  mask=np.isin(np.arange(N)//8,test)
  tr,te=np.where(~mask)[0],np.where(mask)[0]
  model=ExtraTreesRegressor(n_estimators=128,random_state=101).fit(X[tr][:,q],A[tr])
  P=model.predict(X[te][:,q])
  for j,p in zip(te,P):
   d=(X[tr][:,q]!=X[j,q]).sum(axis=1)
   score('nearest',b,j,q,A[tr[d.argmin()]])
   score('tied_mean',b,j,q,A[tr[d==d.min()]].mean(0))
   score('trees',b,j,q,p)
 for j in range(N):
  for name in ('fixed','active'):
   s=np.arange(N)
   qs=[]
   for t in range(b):
    u=q[t] if name=='fixed' else choose(s,set(range(32))-set(qs))
    qs.append(u)
    s=s[X[s,u]==X[j,u]]
   assert j in s
   score(name,b,j,qs,A[s].mean(0),s[0],len(s))
with open('trials.csv','w',newline='') as out:
 w=csv.writer(out)
 w.writerow('method budget id questions guess remaining id_hit all32 all64 bits32 flipped possible gates'.split())
 w.writerows(logs)
with open('summary.csv','w',newline='') as out:
 w=csv.writer(out)
 w.writerow('method budget id_hits singletons all32 all64 bits32 flipped possible'.split())
 for b in (8,16,32):
  for name in ('nearest','tied_mean','trees','fixed','active'):
   l=[r for r in logs if r[:2]==[name,b]]
   assert len(l)==480
   vals=np.array([r[6:12] for r in l]).sum(0).tolist()
   row=[name,b,vals[0] if name in ('fixed','active') else '-',sum(r[5]==1 for r in l) if name in ('fixed','active') else '-',*vals[1:]]
   print(*row); w.writerow(row)
print('example')
for j in range(N):
 for k in range(j):
  conflict=np.where((X[j,16:]==1)&(F[j]!=F[k])&(G[j]!=G[k]))[0]
  if np.array_equal(X[j],X[k]) and len(conflict):
   print(k,j,conflict);quit()
