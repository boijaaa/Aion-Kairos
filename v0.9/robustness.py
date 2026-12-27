"""Exploratory subgroup check; condition the placebo on disagreement as well."""
if not __debug__:
    raise SystemExit("Checks require assertions. Disable -O and PYTHONOPTIMIZE.")

from summarize import save,out
import numpy as np,csv,gzip
def main():
    with gzip.open(out/'hist.csv.gz','rt') as f: raw=list(csv.reader(f))[1:]
    rows=[]
    for probes in ('ordinary','random'):
        data=[r[1:] for r in raw if r[0]==probes]
        role=np.repeat([0,1],len(data))
        order,ea,eb,a,b,m,da,db,dab,au,bu,mu,dau,dbu,dabu,dp,w=np.array(2*data,dtype=np.int64).T
        different=(dab!=0)|(dp!=0)
        x=np.where(role,eb,ea)>0;y=np.where(role,ea,eb)>0
        for t,sa,sb,mid in [(12,a,b,m),(18,au,bu,mu)]:
            own=(np.where(role,sb,sa)==0);peer=(np.where(role,sa,sb)==0)
            for tie,z in [('middle',mid==0),('coin',(own.astype(float)+peer)/2)]:
                old=np.where(y,own,z)
                new=np.where(y,z,peer)
                triggered=np.where(x&y,new,old)
                sym=np.where(x,new,old)
                k=4*order+2*role+y
                prob=(np.bincount(k,weights=w*different*x)/np.maximum(1,np.bincount(k,weights=w*different)))[k]
                placebo=prob*new+(1-prob)*old
                for i in [-1]+list(range(20)):
                    weights=w*different*((order==i) if i>=0 else 1)
                    n=int(weights.sum())
                    def pct(b):return 100*(weights*b).sum()/n
                    rows.append(dict(probes=probes,stage=t,tie=tie,order=i,n=n,unjudged=pct(z),other=pct(old),
                                  triggered=pct(triggered),always=pct(sym),sham=pct(placebo),diff_pp=pct(sym)-pct(old)))
    save('disagreement.csv',rows)
    for r in rows:
        if r['order']==-1:
            ds=[z['diff_pp'] for z in rows if z['order']>=0 and all(r[k]==z[k] for k in ['probes','stage','tie'])]
            print(*[round(x,5) if isinstance(x,float) else x for x in r.values()],sum(d>0 for d in ds))
if __name__=='__main__':main()
