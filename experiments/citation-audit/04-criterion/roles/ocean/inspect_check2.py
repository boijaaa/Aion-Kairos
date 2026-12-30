import numpy as np
n=np.load('new.npz')
p=np.load('past.npz')
q=n['pred'];r=n['rep'].sum(1)
miss=(r==3)&(q<.5);old=(r==3)&(p['pred'].max(0)<.5)
for m in ((r==3),miss,miss&old):
 print('cases,count,by claim', (m.sum(1)>0).sum(),m.sum(),m.reshape(-1,30,4).sum((0,1)))
 print('Reported',m[n['report']>=0].sum())
print('reports',np.bincount(n['report']+1))
for lo,hi in zip([0,.2,.4,.5,.6,.8],[.2,.4,.5,.6,.8,1]):
 m=(q>=lo)&(q<hi)
 print(lo,hi,m.sum(),q[m].mean(),r[m].mean()/3,miss[m].sum())
