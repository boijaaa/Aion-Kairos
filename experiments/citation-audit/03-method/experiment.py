from base import *
# Precompute only public structural implications for inference. Observations stay in environment.
def worlds(seeds,ns):
 out=[]
 for seed,n in zip(seeds,ns):
  P,p,t,k,u,v=generate(seed,n)
  D=np.eye(N,dtype=np.int16)
  for i in range(N):
   for j in np.flatnonzero(P[i]):D[i]^=D[j]
  H=np.vstack([D.T,np.zeros(N)]).astype(np.float32)
  deg=(P.reshape(30,4,30,4).sum((1,3))>0).sum(0)
  obs=((t!=p)^(v<.1)).reshape(3,30,4)
  test=((t!=p)^(np.random.default_rng(1000000+seed).random(N)<.1))
  out.append((H,deg,obs,test,np.isin(np.arange(30),k//4)))
 return tuple(map(np.array,zip(*out)))
def simulate(env,W,mode='policy',budget=12):
 H,deg,obs,_,_=env
 B=len(H);J=len(W);ix=np.arange(B)[:,None]
 w=np.ones((B,J,121),np.float32);w[:,:,120]=120;w/=240
 count=np.zeros((B,J,30),int);err=count.copy();history=[]
 for step in range(budget):
  q=w@H
  mass=w[:,:,:120].reshape(B,J,30,4).sum(-1)
  if mode=='active':score=(q*(1-q)).reshape(B,J,30,4).sum(-1)
  else:
   F=[np.broadcast_to(deg[:,None,:],count.shape)/10,np.broadcast_to(np.arange(30),count.shape)/30,count/3,err/3,q.reshape(B,J,30,4).sum(-1),mass]
   score=sum(x*W[None,:,j,None] for j,x in enumerate(F))
  jitter=np.random.default_rng(9000+step).random((B,1,30))
  i=np.where(count<3,score+jitter*1e-7,-1e9).argmax(-1)
  loc=(ix,np.arange(J)[None,:],i)
  diff=obs[ix,count[loc],i]
  count[loc]+=1;err[loc]+=diff.sum(-1)
  expected=H.reshape(B,121,30,4)[ix,:,i,:]
  w*=9.**(-np.sum(expected!=diff[:,:,None,:],-1));w/=w.sum(-1,keepdims=True)
  history.append(i)
 assert count.max()<=3
 return w,np.array(history)
def fit():
 rng=np.random.default_rng(40);W=np.zeros(6);log=[]
 for g in range(12):
  env=worlds(range(10000+96*g,10096+96*g),rng.integers(0,3,96))
  candidates=np.vstack([W,W+rng.normal(size=(11,6))*.7])
  w,_=simulate(env,candidates)
  pred=.1+.8*(w@env[0])
  loss=((pred-env[3][:,None,:])**2).mean((0,2))
  j=loss.argmin(); W=candidates[j]
  log.append([g,float(loss[0]),float(loss[j]),int(j),W.tolist()])
 json.dump(log,open('learning.json','w'))
 return W
if __name__=='__main__':
 W=fit(); print(W,flush=True)
 rows=[]
 for n in (0,1,2):
  E=worlds(range(300),[n]*300)
  for m in ['learned','random','active','static','no_memory']:
   V=W.copy()
   if m=='random':V[:]=0
   if m=='static':V[3:]=0
   if m=='no_memory':V[2:4]=0
   for b in [6,12,24]:
    w,h=simulate(E,V[None,:],m,b)
    mass=w[:,0,:120].reshape(300,30,4).sum(-1)
    a=np.where(mass.max(1)>=.9,mass.argmax(1),-1)
    hit=(a>=0)&E[4][np.arange(300),a];wrong=(a>=0)&~hit
    if n==1 or b==12:print(n,m,b,sum(hit),sum(wrong),flush=True)
    for i in range(300):rows.append([i,n,m,b,a[i],int(hit[i]),int(wrong[i]),h[:,i,0].tolist()])
 with open('results.csv','w',newline='') as f:
  z=csv.writer(f);z.writerow('seed roots mode budget prediction hit wrong order'.split());z.writerows(rows)
