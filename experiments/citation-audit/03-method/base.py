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
