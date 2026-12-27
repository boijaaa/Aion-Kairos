import gzip
import numpy as np,csv
from circuits import R
rows=list(csv.DictReader(gzip.open('results.csv.gz','rt')))
for it in ('0','600'):
 for a in 'ABCD':
  stats=[]
  for s in range(5):
   part=[r for r in rows if r['step']==it and r['arm']==a and int(r['seed'])==s]
   assert len(part)==480
   x=np.array([int(r['correct16']) for r in part])
   qs=np.array([list(map(int,r['queries'].split())) for r in part])
   assert all(len(set(q))==16 for q in qs)
   # across circuits within each fold: distinct ordered paths and sets
   n=len(set((r['fold'],r['queries']) for r in part))
   stats.append([x.mean()/16,(x==16).mean(),np.mean([float(r['balance_gain']) for r in part]),n,(qs>=16).mean()])
  if stats: print(it,a,len(part),np.round(np.mean(stats,0),5),np.round(np.array(stats)[:,0],4))
assert len(rows)==19200
assert len(set((r['seed'],r['id'],r['arm'],r['step']) for r in rows))==19200
for a in 'ABCD':
 diffs=[]
 for s in range(5):
  part=[r for r in rows if r['step']=='600' and r['arm']==a and int(r['seed'])==s]
  assert len(part)==480
  diffs.append(np.mean([(float(r['correct16'])-float(r['replay16']))/16 for r in part]))
 print(a,'own minus replay',np.mean(diffs),np.round(diffs,5))
