from pathlib import Path
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
import csv,json,sys
import numpy as np
import benchmark,lab
from actor import Actor
from lab import ROOT
BATCH=1024
STEPS=650
RATES={'main':.65,'live':.65,'blind':.65,'small':.15,'shuffle':.65}
def table(p,rows):
    with p.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def dump(p,d):p.write_bytes((json.dumps(d,sort_keys=True,indent=1)+'\n').encode())
def initial(out):
    out.mkdir(exist_ok=True,parents=True)
    items=benchmark.make()
    scores,blocks=benchmark.compile_losses(items)
    dump(out/'tasks.json',items);dump(out/'block.json',blocks)
    return np.asarray(scores['train'][:256],dtype=np.int64)
def learn(rep,rule,lookup,config):
    lab.validate_prior(rule,lab.permutation(rep))
    rng=np.random.default_rng(620000+rep)
    shuffler=np.random.default_rng(6042100+rep)
    agent=Actor(rule['decoder'],RATES[config])
    log=[]
    world=config if config in ['blind','live'] else 'replay'
    for k in range(1,STEPS+1):
        b=lab.prepare(lab.cohort(rng,BATCH),lookup)
        r=agent.plan(b['st'])
        r.flags.writeable=False
        a,z=lab.scores(b)
        u=agent.act(b['st'],a,z,rng.random((BATCH,8)))
        ret=lab.operate(b,r,u,a,z,lookup,world)
        loss=ret['total']
        if config=='shuffle':loss=shuffler.permutation(loss)
        agent.update(loss)
        if k==1 or k%10==0:
            v=agent.act(b['st'],a,z)
            for flag in [0,1]:
                j=b['seen']==flag
                log.append(dict(rep=rep,config=config,batch=k,prior=flag,n=int(j.sum()),
                    sampled=int(np.any(r[j]!=u[j],1).sum()),greedy=int(np.any(r[j]!=v[j],1).sum()),
                    failures=int(ret['total'][j].sum())))
    return dict(rep=rep,config=config,eta=RATES[config],decoder=rule['decoder'],
          w=agent.w.round(10).tolist()),log

def part(out,rep):
    raw=json.loads((out/'block.json').read_text())['train']
    lookup=np.array([sum(raw[k][0][(word>>k)&1] for k in range(8)) for word in range(256)])
    dev,rule=lab.get_prior()[rep]
    models=[];logs=[]
    for name in RATES:
        m,l=learn(rep,rule,lookup,name)
        models.append(m);logs.extend(l)
    dump(out/f'policy_{rep}.json',models)
    table(out/f'learning_{rep}.csv',logs)
    print('trained',rep,flush=True)
def train(out,workers=4):
    from concurrent.futures import ProcessPoolExecutor
    initial(out)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        jobs=[pool.submit(part,out,i) for i in range(8)]
        for job in jobs:job.result()
if __name__=='__main__':train(ROOT/'results')
