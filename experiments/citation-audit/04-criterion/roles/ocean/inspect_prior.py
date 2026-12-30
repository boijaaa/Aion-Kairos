import numpy as np
d=np.load('work.npz');H=d['H'][:,:120].astype(float);Y=d['y'];D=d['degree']
def prior(stop=12,late=.08,last=.05,deg=0,slope=0):
 w=np.where(np.arange(30)<stop,(1-late)/stop,late/max(1,30-stop))
 w=w[None,:]*np.exp(deg*D+slope*np.arange(30))
 w/=w.sum(axis=1,keepdims=True)
 return (w[:,:,None]*np.array([(1-last)/3]*3+[last])).reshape(-1,120)
def scores():
 a=H*(2*Y.astype(float)-1)[:,None,:]
 m=a.sum(-1)
 r=(m[:,:,None]+m[:,None,:]-2*a@H.transpose(0,2,1))
 return 9.**m,9.**r
S,T=scores()
def fit(w):
 mix=np.array([.2,.6,.2])
 # Two distinct papers
 mask=np.arange(120)[None,:]//4!=np.arange(120)[:,None]//4
 pairs=w[:,:,None]*w[:,None,:]*mask
 pairs/=pairs.sum((1,2),keepdims=True)
 U=np.stack([np.ones(len(H)),(S*w).sum(1),(T*pairs).sum((1,2))],1)
 for i in range(50):
  z=U*mix
  z=z/z.sum(1,keepdims=True)
  mix=z.mean(0)
 return (np.log(U@mix).sum(),mix)
if __name__=='__main__':
 for k,vals in dict(stop=[6,8,10,11,12,13,14,15,18,24,29],late=[0,.05,.15,.25,.4,.6],last=[.001,.025,.05,.1,.2,.25],deg=[-.2,-.1,0,.1,.2,.3,.4],slope=[-.2,-.1,-.05,0,.05,.1,.2]).items():
  for val in vals:
   print(k,val,fit(prior(**{k:val})))
