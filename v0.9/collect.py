"""Run from this directory with Python >=3.10, numpy, gcc + OpenMP."""
if not __debug__:
    raise SystemExit("Checks require assertions. Disable -O and PYTHONOPTIMIZE.")

from pathlib import Path
import ctypes as ct
import subprocess, csv, random, tempfile
import numpy as np
from circuits import R
from collections import Counter
out=Path('results');out.mkdir(exist_ok=True)
order_count=20
ref=list(csv.DictReader(open('published.csv')))
def orders():
    rng=random.Random(4242)
    for i in range(order_count):
        a,b=[],[]
        for k in (0,16):
            a+=rng.sample(range(k,k+16),16)
            b+=rng.sample(range(k,k+16),16)
        yield a+b+random.Random(8300+i).sample(range(32),32)
# Frozen/revised, own/peer and AB losses in 14 held-out questions, changes in predictions.
# Save a lossless histogram for these analyses (not individual trajectories).
def main():
    import gzip
    with tempfile.TemporaryDirectory() as tmp:
        lib=Path(tmp).resolve()/'audit.so'
        subprocess.run(['gcc','-O3','-march=native','-fopenmp','-shared','-fPIC','audit.c','-o',str(lib)],check=True)
        obj=ct.CDLL(str(lib));obj.init()
    obj.run_order.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_int]
    seq=list(dict.fromkeys(r[:32] for r in R))
    assert len(seq)==264
    for i,r in enumerate(R):
        assert sum(v<<k for k,v in enumerate(r[:32]))==(ct.c_uint32*480).in_dll(obj,'S')[i]
    n=sum(len(range((k*7)%121,480**2,121)) for k in range(264))
    data=np.empty((n,16),dtype=np.uint8)
    with gzip.open(out/'hist.csv.gz','wt',newline='') as f,open(out/'examples.csv','w',newline='') as e:
        w=csv.writer(f);v=csv.writer(e)
        w.writerow('probe order auditA auditB A12 B12 AB12 dA12 dB12 dAB12 A18 B18 AB18 dA18 dB18 dAB18 probe_distance weight'.split())
        v.writerow('probe order stage self role_failed peer_failed effect true_id a0 b0 a12 b12 m12 a18 b18 m18 questions values'.split())
        for p,mode in enumerate(['ordinary','random']):
            for i,oo in enumerate(orders()):
                o=np.array(oo,dtype=np.int32)
                ex=np.zeros((32,48),dtype=np.int32)
                count = obj.run_order(o.ctypes.data,data.ctypes.data,n,ex.ctypes.data,p)
                assert count == n
                assert data[:,0].sum()==913994
                err=100*int(data[data[:,11]>0,0].sum())/913994
                if p==0:assert abs(err-float(ref[i]['A']))<0.00000501,(err,ref[i])
                # group repeated loss configurations, using packed bytes
                keys=data.copy();keys[:,0]=0
                _,ind,inv=np.unique(keys.view('V16').ravel(),return_index=True,return_inverse=True)
                totals=np.bincount(inv.reshape(-1),weights=data[:,0])
                for row,count in zip(data[ind],totals):
                    w.writerow([mode,i,*row[1:16],int(count)])
                for j,x in enumerate(ex):
                    if x[0]:
                        y=next(h for h,r in enumerate(R) if r[:32]==seq[x[1]])
                        v.writerow([mode,i,12+6*(j>>4),'AB'[(j>>3)&1],(j>>2)&1,(j>>1)&1,['fix','harm'][j&1],y,*x[2:10],' '.join(map(str,x[10:46:2])),''.join(map(str,x[11:46:2]))])
                f.flush();e.flush()
                print(mode,i,n,round(err,5),flush=True)
if __name__=='__main__':main()
