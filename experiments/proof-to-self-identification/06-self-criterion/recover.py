"""Relearn the anonymous instruments. No data from the calibration run."""
import os
for v in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):os.environ[v]='1'
from random import Random
from pathlib import Path
from itertools import combinations
import json,csv,hashlib
import numpy as np
import lab,discover,benchmark
ROOT=Path(__file__).resolve().parent
def dump(p,obj):
    p.write_bytes((json.dumps(obj,sort_keys=True,indent=1)+'\n').encode())
def table(path,rows):
    with path.open('w',encoding='utf8',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        wr.writeheader();wr.writerows(rows)
def views(y,times):
    return [np.ascontiguousarray(np.stack((y[...,i],y[...,j]),axis=-1)) for i,j in times]
def recover(out):
    out.mkdir(parents=True,exist_ok=True)
    tasks=benchmark.make()
    scores,raw=benchmark.compile_losses(tasks)
    dump(out/'tasks.json',tasks)
    dump(out/'block.json',raw)
    assert hashlib.sha256((ROOT/'previous'/'traces.csv').read_bytes()).hexdigest()=='959b23a0a642cd09878d3cb115f1118b8a85efd119ae39248a27512f1050cf9e'
    codes=[]
    panels=[]
    for rep in range(8):
        r=Random(167324+rep)
        times=[list(pair)[::r.choice([-1,1])] for pair in r.sample(list(combinations(range(49),2)),24)]
        layout=lab.panel(rep)
        train=lab.build(rep,scores['train'],1024,'train')
        z=lab.readouts(train,layout,list(range(49)),raw['train'])
        p=discover.plan(views(z,times))
        # Save anonymous questions before any audit against physical locations.
        panels.append(dict(rep=rep,layout=layout,times=times,**p))
        test=lab.build(rep,scores['test'],512,'test')
        y=lab.readouts(test,layout,list(range(49)),raw['test'])
        start,goal,gauge,truth,delta=test
        mirror=(start,goal,gauge^start,1-truth,delta)
        assert np.array_equal(y,lab.readouts(mirror,layout,list(range(49)),raw['test'],'mirror'))
        v=views(y,times)
        for i in range(len(y)):
            code,k=discover.ask(p['steps'],lambda u,a,m:v[u][i,a,m].tolist())
            codes.append(dict(rep=rep,case=i//2,member=i%2,code=code,queries=k))
        print('anonymous panel',rep,flush=True)
    dump(out/'instruments.json',panels)
    table(out/'codes.csv',codes)
if __name__=='__main__':recover(ROOT/'results')
