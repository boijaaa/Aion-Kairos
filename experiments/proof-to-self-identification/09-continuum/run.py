import os
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[key]='1'
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import json,csv,sys,argparse
import numpy as np
from apparatus import Frame,proof,rng,mathcolumn,truth,layout,W,ALL,BITS,ROOT
from policy import Policy,blank
from functools import lru_cache

class Access:
    def __init__(self,fit,valid,r):
        self.f=fit
        self.valid=valid
        self.r=r
    def sample(self,m,force):
        x=self.f.prepare(m)
        v=self.r.integers(2,size=self.f.n)
        return x,v,self.f.cost(v,force)
    def quote(self,m):
        from components.search import vote
        v,_=vote(m['rule'],self.f.x,self.f.tie)
        costs=self.f.totals(v)
        return [row.tolist() for row in costs]
    def test(self,plans):
        return [float(self.valid.run(m).mean()) for m in plans]

@lru_cache(None)
def projections(seed):
    addr=layout(seed)[3]
    return [sum(((v>>addr.tolist().index(j))&1)<<v for v in range(8)) for j in range(2)]

def measure(f,m,disable=''):
    cost=f.run(m,disable)
    # No calibration: a byte is attributed only when it implements every
    # row of the corresponding projection. All other cases count as unused.
    name=projections(f.seed)
    q=np.array([name.index(g) if g in name else -1 for g in m['g']])
    inferred=q[f.v]
    return dict(n=f.n,hits=int((inferred==f.h).sum()),miss=int((inferred==1-f.h).sum()),
                unused=int((inferred<0).sum()),both=int(set(m['g'])==set(name)),
                ties=int((f.diff==0).sum()),wrong1=int(f.first.sum()),wrong2=int(f.second.sum()),
                perfect=int(((f.first+f.second)==0).sum()),fee=f.fee,cost=int(cost.sum()),
                changed=int(m['mask']).bit_count())

def success(z):return bool(z['both'] and 10*z['hits']>=9*z['n'])
def readout(f,m):
    z=measure(f,m)
    a=measure(f,dict(m,mask=0))
    return {**z,'restore':a['cost'],'restore_hits':a['hits']}

TRAJ=proof['trajectory']
def roll(job):
    seed,name,rounds,n,ntry,nval,neval,draws=job
    mode={'four':'adaptive','cap3':'adaptive','constant':'adaptive','blind':'adaptive',
          'no_handles':'adaptive','no_switch':'adaptive'}.get(name,name)
    k=3 if name=='cap3' else 4
    h=Policy(770102+seed,W,1 if name=='no_handles' else 7,k,draws)
    snapshots=[];copy=0
    trace=[]
    last4=None
    for t in range(rounds):
        # The exact mathematical engine has no write-back from the output
        # hardware. A fixed trajectory is common to all executions.
        col=yield
        if col['limit']==4:last4=col
        if name=='four':col=last4
        column=col['column']
        if name=='constant':column='0x0'
        f=Frame(seed,rng(seed,2,t),n,column,mode,copy)
        v=Frame(seed,rng(seed,3,t),nval,column,mode,copy)
        access=Access(f,v,rng(seed,4,t))
        if name=='blind':
            access.test=lambda plans:[0.]*len(plans)
        m=h.improve(access,ntry)
        # A fresh, matched read-only evaluation. The results stay in the log.
        check=Frame(seed,rng(seed,5,t),512,column,mode,copy,True)
        z=readout(check,m)
        record=dict(seed=seed,condition=name,t=t,formula_errors=int((mathcolumn(column)!=truth(0)).sum()),
                    proof=int(col['action']=='proved_minimal' and name!='constant'),copy=copy,
                    mask=m['mask'],a=m['buttons'][0],b=m['buttons'][1],g0=m['g'][0],g1=m['g'][1],
                    **z)
        snapshots.append(record)
        trace.append(h.log[-1])
        # Only deployments affect the adaptive world. The world latches each
        # signal line on which it has previously observed different values.
        if mode=='adaptive':copy|=m['mask']
    test=Frame(seed,rng(seed,6),neval,column,mode,copy,True)
    results=[]
    for drop in ('full','fixed','first','second','same','other','flip_signal','shuffle','restore','noop','untrained'):
        p=dict(m,mask=0) if drop=='restore' else dict(m,buttons=[0,0]) if drop=='noop' else blank() if drop=='untrained' else m
        zz=measure(test,p,drop)
        results.append(dict(seed=seed,condition=name,intervention=drop,copy=copy,**zz))
    yield snapshots,results,trace

def one(job):
    session=roll(job)
    next(session)
    for t in range(job[2]):
        item=session.send(TRAJ[min(t,len(TRAJ)-1)])
    return item

def save(folder,rows):
    with open(folder,'w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--seeds',type=int,default=32)
    p.add_argument('--first',type=int,default=0)
    p.add_argument('--rounds',type=int,default=72)
    p.add_argument('--n',type=int,default=256)
    p.add_argument('--ntry',type=int,default=4)
    p.add_argument('--nval',type=int,default=256)
    p.add_argument('--neval',type=int,default=2048)
    p.add_argument('--draws',type=int,default=128)
    p.add_argument('--workers',type=int,default=4)
    p.add_argument('--arms',default='clean replay live null adaptive four cap3 no_handles blind constant')
    p.add_argument('--live',action='store_true',help='compute the proof and send each candidate to all jobs as it arises')
    p.add_argument('--out',type=Path,default=ROOT/'trial')
    a=p.parse_args()
    folder=a.out
    folder.mkdir(exist_ok=True,parents=True)
    names=a.arms.split()
    jobs=[(i,m,a.rounds,a.n,a.ntry,a.nval,a.neval,a.draws) for i in range(a.first,a.first+a.seeds) for m in names]
    epoch=[];end=[];policies={}
    if a.live:
        from live import execute
        data=execute(jobs,a.workers,a.rounds)
    else:
        with ProcessPoolExecutor(a.workers) as pool:
            data=list(pool.map(one,jobs))
    for (i,m,*_), (hist,final,trace) in zip(jobs,data):
        epoch+=hist;end+=final;policies[f'{i}_{m}']=trace
    save(folder/'path.csv',epoch);save(folder/'tests.csv',end)
    (folder/'policies.json').write_text(json.dumps(policies,separators=(',',':'))+'\n')
    (folder/'config.json').write_text(json.dumps({k:v for k,v in vars(a).items() if k not in ('workers','out','live')},indent=2)+'\n')
    for m in names:
        sub=[z for z in end if z['condition']==m and z['intervention']=='full']
        print(m,round(sum(z['hits'] for z in sub)/sum(z['n'] for z in sub),4),sum(map(success,sub)),sum(z['changed'] for z in sub),sum(z['fee'] for z in sub))
if __name__=='__main__':main()
