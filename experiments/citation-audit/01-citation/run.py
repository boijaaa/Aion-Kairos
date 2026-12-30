import numpy as np,csv,json
from ak import restore
N=120
def generate(seed,count):
 r=np.random.default_rng(seed)
 P=np.zeros((N,N),np.int16)
 for i in range(4,N):
  j=r.integers(4)
  P[i,4*r.integers(i//4)+j]=1
  if r.random()<.25:P[i,4*r.integers(i//4)+r.integers(4)]=1
 # fresh fourth result in every paper
 P[3::4]=0
 base=r.integers(2,size=N)
 roots=r.choice([i for i in range(48) if i%4!=3],count,replace=False)
 truth=base.copy();pub=base.copy()
 for i in range(N):
  truth[i]^=int(P[i]@truth)%2
  pub[i]^=int(P[i]@pub)%2 ^ int(i in roots)
 return P,pub,truth,roots,r.random((3,N)),r.random((3,N))
def infer(P,pub,obs,mode):
 # propagation of a single local discrepancy through binary dependencies
 D=np.eye(N,dtype=np.int16)
 if mode!='local':
  for i in range(N):
   for j in np.flatnonzero(P[i]):D[i]^=D[j]
 evidence=np.where(obs<0,0,np.where(obs!=pub,1,-1)).sum(0)
 flags=np.zeros(N,dtype=bool); chosen=[]
 if mode=="local":flags=evidence>=2;chosen=np.flatnonzero(flags).tolist()
 while mode!="local":
  scores=D.T@(evidence*np.where(flags,-1,1))
  best=scores.max()
  if best<4 or (scores==best).sum()>1:break
  k=int(scores.argmax());chosen.append(k);flags^=D[:,k].astype(bool)
 if mode=='whole':
  for k in chosen:
   flags[k//4*4:k//4*4+4]=True
  for i in range(4,N,4):
   if (P[i:i+4]@flags).any():flags[i:i+4]=True
 # 4 slots x 30 papers, paired keep/quarantine scores
 z=np.zeros((4,65));z[:,:30]=1
 mem=np.zeros((4,1,65));mem[:,:,30:60]=1
 att=flags.reshape(30,4).T[:,None,:].astype(float)
 y=restore(z,mem,np.arange(60),att)
 keep=(y[:,:30]>y[:,30:60]).T.flatten()
 assert np.array_equal(keep,~flags)
 return chosen,keep
rows=[]
for seed in range(300):
 for n in [0,1,2]:
  P,p,t,k,u,v=generate(seed,n)
  for label,rate in [('none',0),('sparse',.2),('dense',.8)]:
   obs=np.where(u<rate,t^(v<.1),-1)
   for mode in ['graph','whole','local']:
    c,keep=infer(P,p,obs,mode)
    after=np.arange(N)//4>(min(k)//4 if n else -1)
    valid=after&(p==t);bad=after&(p!=t)
    rows.append([seed,n,label,mode,str(k.tolist()),str(c),int(set(c)==set(k)),int(set(np.array(c,dtype=int)//4)==set(k//4)),int(bool(c)),valid.sum(),(valid&keep).sum(),bad.sum(),(bad&~keep).sum(),int(np.array_equal(keep,p==t))])
   if seed==5 and n==1 and label=='dense':
    json.dump(dict(parents=[np.flatnonzero(a).tolist() for a in P],published=p.tolist(),observations=obs.tolist(),truth=t.tolist(),source=k.tolist(),estimate=infer(P,p,obs,'graph')[0]),open('example.json','w'))
with open('results.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow('seed n input method sources inferred exact_claim exact_paper alarm valid kept invalid removed perfect'.split());w.writerows(rows)
for n in range(3):
 for l in ['none','sparse','dense']:
  for m in ['graph','whole','local']:
   if m!='graph' and l!='dense':continue
   a,b,c,d,e,f,g,h=np.array([x[6:] for x in rows if x[1:4]==[n,l,m]]).sum(0)
   print(n,l,m,a,b,c,d,e,f,g,h,round(e/d,4),round(g/max(f,1),4))
