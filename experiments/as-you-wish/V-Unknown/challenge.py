"""Separate evaluator. Rebuild the three announced policies over all tables and starts."""
from control import *
import random
from functools import cache
from importlib import import_module
for k in 'ABC':sys.path.append(str(Path(k).resolve()))
a=import_module('exp3')
b=import_module('probe')
c=import_module('changed')
@cache
def act(m,key,h):
 if m=='A':return a.bird(key,h)
 if m=='B':return b.moves(key,h)
 return tuple(c.action(x,key[-1]) for x in X)
def collect():
 # enumerate and retain the earliest tie among all legal messages
 from hypotheses import prior_self
 z=np.zeros((3,3,4,68,16),dtype=np.int32)
 for w,t in enumerate(T):
  ids=LEGAL[w]
  ks=[KEYS[i] for i in ids]
  hh=[prior_self(t,k) for k in ks]
  for g,m in enumerate("ABC"):
   for j,delta in enumerate((-1,0,1)):
    # modulo only matters in the auxiliary +1 test
    actions=np.array([act(m,k[:-1]+((k[-1]+delta)%16,),h) for k,h in zip(ks,hh)],dtype=np.int16)
    assert all(set(actions[:,x])<=set(UP[x]) for x in X)
    u=np.broadcast_to(t,actions.shape)
    for d in range(1,6):
     best=np.column_stack([u[:,o].min(1) for o in DN])
     u=best[np.arange(len(actions))[:,None],actions]
     if d>1:z[g,j,d-2,w]=np.array(ids)[u.argmin(0)]
 return z
def packet(p):
 return sorted([(x,)+KEYS[k] for line in p for x,k in enumerate(line)])
def decode(m,p):
 obs=packet(p)
 if m=='A':return a.infer([r for r in obs if r[0]==3])
 if m=='B':return b.infer(obs)
 return c.predict(obs)
def report(z):
 out=[]; ident=[]
 for g,m in enumerate("ABC"):
  data=z[g]
  obs=packet(data[0,2])
  random.Random(52807).shuffle(obs)
  write(m+'/batch.csv','start p q c1 c2 c3',obs)
  ps=[Counter(packet(x)) for x in data.reshape(-1,68,16)]
  assert all(decode(m,p)==d for d,p in enumerate(data[1],2))
  for n,pm in enumerate(ps):
   left=[i for i,q in enumerate(ps) if pm==q]
   try:v=decode(m,data[n//4,n%4])
   except (ValueError,KeyError,AssertionError):v='reject'
   dist=[sum((pm-q).values()) for q in ps[4:8]]
   out.append([m,n//4-1,n%4+2,v,*dist,len(left),len({i%4 for i in left})])
  for d,e in combinations(range(4),2):
   diff=ps[4+d]-ps[4+e]
   filtered=sum(k for o,k in diff.items() if o[1:3]!=(1,0))
   ident.append([m,d+2,e+2,sum(diff.values()),filtered])
  print(m,'stress',out[-10],'num joint distinct',len({signature(np.sort(q,axis=0)) for q in data.reshape(-1,68,16)}))
 write('stress.csv','run offset depth decoded gap2 gap3 gap4 gap5 pairs_left depths_left',out)
 write('separation.csv','run depth1 depth2 entries_without_match exclude_OR',ident)
if __name__=='__main__':
 z=collect();report(z);np.save('extra.npy',z)
