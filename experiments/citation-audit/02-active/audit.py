from base import *
def audit(P,p,ask,mode,seed):
 D=np.eye(N,dtype=np.int16)
 for i in range(N):
  for j in np.flatnonzero(P[i]):D[i]^=D[j]
 H=np.vstack([D.T,np.zeros(N)]).astype(float)
 weights=np.r_[np.ones(N)/N,1.]
 rng=np.random.default_rng(seed+9000)
 cnt=np.zeros(30,int);hist=[]
 degree=(P.reshape(30,4,30,4).sum((1,3))>0).sum(0)
 for step in range(30):
  if mode=='random':s=np.zeros(30)
  elif mode=='cited':s=degree.astype(float)
  else:
   q=(weights/weights.sum() if mode=='active' else np.r_[np.ones(N)/N,1.]/2)@H
   s=(q*(1-q)).reshape(30,4).sum(1)
  s[cnt>=3]=-1
  i=int(rng.choice(np.flatnonzero(s==s.max())))
  cols=slice(4*i,4*i+4)
  diff=ask(i,cnt[i])!=p[cols];cnt[i]+=1
  weights*=9.**(-np.sum(H[:,cols]!=diff,axis=1));weights/=weights.sum()
  # posterior probability by paper
  mass=weights[:-1].reshape(30,4).sum(1)
  pred=int(mass.argmax()) if mass.max()>=.9 else -1
  hist.append([i,diff.astype(int).tolist(),pred,round(float(mass.max()),6)])
  if step+1 in (3,6,12,24,30):
   yield step+1,pred,len(set(x[0] for x in hist)),hist.copy()
rows=[]
for seed in range(300):
 for n in (0,1,2):
  P,p,t,k,u,v=generate(seed,n)
  def ask(i,j):
   a=slice(4*i,4*i+4)
   return t[a]^(v[j,a]<.1)
  for m in ('active','fixed','random','cited'):
   for b,a,d,h in audit(P,p,ask,m,seed):
    rows.append([seed,n,m,b,d,a,str(k.tolist()),int(a in k//4),int(a>=0 and a not in k//4),int(a<0),int(any(x[0] in k//4 for x in h)),str([x[0] for x in h])])
    if seed==5 and n==1 and m=='active' and b==30:json.dump(dict(roots=k.tolist(),history=h),open('trace.json','w'))
with open('runs.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow('seed n method budget distinct prediction roots hit wrong silent visited sequence'.split());w.writerows(rows)
for n in (0,1,2):
 for m in ('active','fixed','random','cited'):
  for b in (3,6,12,24,30):
   r=[x for x in rows if x[1:4]==[n,m,b]]
   a=np.array([x[7:11] for x in r])
   assert len(r)==300 and (a[:,:3].sum(1)==1).all()
   print(n,m,b,*a.sum(0),round(np.mean([x[4] for x in r]),2))
