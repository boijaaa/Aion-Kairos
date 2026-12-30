from make import *
from collections import Counter
import csv,importlib.util,argparse
def write(file,rows):
 with open(file,'w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def load(name):
 spec=importlib.util.spec_from_file_location(name,Path('roles')/name/'next.py')
 m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 return m
def verification(seeds,ns,E):
 mask=np.zeros((len(ns),120),bool)
 for i,(s,n) in enumerate(zip(seeds,ns)):
  _,p,t,*_=prev.generate(s,n);mask[i]=p!=t
 labels=np.stack([E[3]]+[np.array([mask[i]^(np.random.default_rng(j*1000000+s).random(120)<.1) for i,s in enumerate(seeds)]) for j in [2,3]])
 return labels,mask
def archive():
 v=np.load('panel.npz'); p,w,Y=v['p'],v['w'],v['Y']
 E,n=cases(20000,300); y,mask=verification(range(20000,20300),n,E)
 assert np.array_equal(y,Y)
 agree=Y.all(0)
 hard=(p<.5).all(1)&agree
 print('persistent, actually wrong, by n, series',hard.sum(),mask[hard].sum(),[hard[n==k].sum() for k in range(3)],hard.any(1).sum())
 rows=[]
 for j in range(9):
  pred=lab.publish(w)[:,j]
  hit=(pred>=0)&E[4][np.arange(len(n)),pred]
  rows.append(dict(generation=j,mse=((p[:,j]-Y)**2).mean(),miss3=(agree&(p[:,j]<.5)).sum(),unbroken=(agree&(p[:,:j+1]<.5).all(1)).sum(),single_n=(n==1).sum(),single_hits=hit[n==1].sum()))
 write('archive.csv',rows)
 write('persistent.csv',[dict(seed=20000+i,claim=k,n=n[i],changed=int(mask[i,k]),maximum=p[i,:,k].max()) for i,k in zip(*np.nonzero(hard))])
def prepare(b):
 ce,_=cases(30000+100*b,96)
 W=bank(b)
 pr,post=bench.run(lab,ce[:3],W)
 seeds=range(50000+200*b,50180+200*b)
 n=np.repeat([0,1,2],60)
 te=prev.worlds(seeds,n)
 y,mask=verification(seeds,n,te)
 p,w=bench.run(lab,te[:3],W)
 return W,ce,pr,post,n,te,y,p,w,mask
def score(b,label,j,p,a,y,truth,n,mask):
 assert a.shape==(180,) and p.shape==(180,120) and np.isfinite(p).all()
 assert np.isin(a,np.arange(-1,30)).all()
 hit=(a>=0)&truth[np.arange(len(a)),a]
 bad=(a>=0)&~hit
 miss=(p<.5)&y.all(0)
 return [dict(batch=b,method=label,index=j,roots=k,hits=hit[n==k].sum(),wrong=bad[n==k].sum(),silent=(a[n==k]<0).sum(),mse=((p[n==k]-y[:,n==k])**2).mean(),miss3=miss[n==k].sum(),miss_truth=((p[n==k]<.5)&mask[n==k]).sum(),false_signal=((p[n==k]>=.5)&~mask[n==k]).sum()) for k in range(3)]
def reference(b):
 # One shared bank for all actors. Calibrate on a separate cohort, then score frozen policies.
 W,ce,pr,post,n,te,y,p,w,mask=prepare(b)
 zs=[]
 for j in range(12):
  zs+=score(b,'bank',j,p[:,j],lab.publish(w)[:,j],y,te[4],n,mask)
 np.savez_compressed('cache/%02d.npz'%b,W=W,H=ce[0],deg=ce[1],obs=ce[2],cy=ce[3],pr=pr,post=post,th=te[0],td=te[1],to=te[2],truth=te[4],n=n,y=y,mask=mask)
 return zs
def summary(rows):
 out=[]
 for name in dict.fromkeys(r['method'] for r in rows):
  for k in (0,1,2):
   def get(s,key):
    return np.array([float(r[key]) for r in rows if r['method']==s and int(r['roots'])==k])
   col=lambda key:get(name,key)
   assert len(col('hits'))==24 and ((col('hits')+col('wrong')+col('silent'))==60).all()
   diff=(col('hits')-get('original','hits'))/60
   lo,hi=np.quantile(np.random.default_rng(110).choice(diff,(10000,24)).mean(1),[.025,.975])
   out.append(dict(method=name,roots=k,changed=int((col('index')!=get('original','index')).sum()),hits=int(col('hits').sum()),wrong=int(col('wrong').sum()),silent=int(col('silent').sum()),delta=round(diff.mean(),6),lower=round(lo,6),upper=round(hi,6),mse=round(col('mse').mean(),7),miss3=int(col('miss3').sum()),miss_truth=int(col('miss_truth').sum()),false_signal=int(col('false_signal').sum())))
 write('summary.csv',out)
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--prepare',action='store_true');args=parser.parse_args()
 if args.prepare:
  archive();Path('cache').mkdir(exist_ok=True)
  from concurrent.futures import ThreadPoolExecutor
  with ThreadPoolExecutor(3) as pool:write('bank.csv',[r for block in pool.map(reference,range(24)) for r in block])
