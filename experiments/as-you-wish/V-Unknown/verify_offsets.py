"""Recheck predictions using a scalar dynamic program, without using the agents' infer() or evaluator's panel construction."""
from control import *
from functools import lru_cache
@lru_cache(None)
def v(t,acts):
 out=[];r=t
 assert all(a in UP[x] for x,a in enumerate(acts))
 for i in range(5):
  r=tuple(min(r[z] for z in DN[y]) for y in acts)
  if i:out.append(r)
 return out
def process(g,w):
 # earliest equivalent legal document wins ties
 table=T[w]
 rep={}
 for idx in LEGAL[w]:
  k=KEYS[idx]
  if g==2 or k[1]==0:
   i=k[-1] if g!=0 or k[0:4]==(1,0,2,3) else -1
   rep.setdefault((True,i),idx)
  else:
   from hypotheses import prior_self
   rep.setdefault((False,tuple(self_moves(prior_self(table,k)))),idx)
 return rep
def action(g,x,c):
 if g==0:
  if x.bit_count()<=1 or x=={5:9,6:10,7:6}.get(c):return x
  if x==6:return 14
  return UP[x][-1]
 if g==1:
  if x==3 or x.bit_count()>=3 or x==0:return x
  if x.bit_count()==2 or c==4:return UP[x][1]
  if c==5 and x in [1,2]:return x+4
  if c in [5,6] and x in [1,2,4]:return x+8
  return x
 if x in (3,5,12) and c<{3:7,5:6,12:5}[x]:return {3:7,5:13,12:14}[x]
 return {6:7,9:13}.get(x,x)
def independent(g,delta,reps):
 y=np.empty((4,68,16),np.int32)
 for w,rep in enumerate(reps):
  scores=[]
  for mark,code in rep:
   if mark:
    r=(code+delta)%16 if code>=0 else -1
    a=tuple(action(g,x,r) for x in X)
   else:a=code
   scores.append(v(T[w],a))
  y[:,w]=np.array(list(rep.values()))[np.argmin(scores,axis=0)]
 return y
def test():
 z=np.load('extra.npy')
 summary=[]
 for g,m in enumerate('ABC'):
  reps=[process(g,w) for w in range(68)]
  allrows=np.concatenate([independent(g,d,reps) for d in range(16)])
  assert (allrows[np.r_[60:64,0:8]]==z[g].reshape(-1,68,16)).all()
  ds=[signature(h) for h in histogram(allrows)]
  f=ds[62]
  matches=[(j//4,j%4+2) for j,y in enumerate(ds) if y==f]
  def depth_ok(j):return len({i%4 for i,t in enumerate(ds) if t==ds[j]})==1
  s=histogram(z[g].reshape(-1,68,16))
  def valid(idx,full):
   return all(np.any(s[i,idx,:]!=s[j,idx,:]) for i,j in combinations(range(12),2) if full or i%4!=j%4)
  def minimum(full):
   if not valid(list(X),full):return '-'
   for n in range(1,17):
    for sub in combinations(X,n):
     if valid(list(sub),full):return ' '.join(map(str,sub))
  summary.append([m,len(set(ds)),sum(depth_ok(j) for j in range(64)),str(matches),minimum(False),minimum(True)])
  print(m,summary[-1])
 write('check.csv','run joint_64 depth_unique_64 matches_offset15_depth4 min_starts_12_depth min_starts_12_joint',summary)
 assert np.all(np.load('matrices.npy')[0,0]==np.load('matrices.npy')[0,:4])
if __name__=='__main__':test()
