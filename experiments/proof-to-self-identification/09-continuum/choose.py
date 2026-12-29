"""Allow the learner to choose between consuming a mathematical event and editing outputs."""
from run import *
from allocate import Allocator

def solve(job):
    seed,name,steps=job
    mode=name if name in ('clean','replay','live','null') else 'adaptive'
    budget=3 if name=='cap3' else 4
    h=Policy(770102+seed,W,1 if name=='no_handles' else 7,budget,128)
    selector=Allocator(seed,name=='coin')
    copy=0
    history=[];log=[]
    # The interface can return only the next event of the shared live run.
    events=iter(TRAJ)
    item=next(events)
    if name=='constant':item=dict(item,column='0x0',step=-1,action='none')
    for t in range(steps):
        decision=selector.pick()
        col=item['column']
        valid=Frame(seed,rng(seed,3,t),256,col,mode,copy)
        start=float(valid.run(h.m).mean())
        if decision==0:
            if name!='constant':
                candidate=next(events,item)
                if name!='four' or candidate['limit']<=4:item=candidate
            col=item['column']
            valid=Frame(seed,rng(seed,3,t),256,col,mode,copy)
            after=float(valid.run(h.m).mean())
            step=dict(before=start,after=after,program=h.m)
        else:
            fit=Frame(seed,rng(seed,2,t),256,col,mode,copy)
            h.improve(Access(fit,valid,rng(seed,4,t)),4)
            step=h.log[-1]
            assert start==step['before']
            after=step['after']
        m=h.m
        selector.receive(decision,after-start)
        # No observation or audit data from the following reads go back.
        check=Frame(seed,rng(seed,5,t),512,col,mode,copy,True)
        z=readout(check,m)
        history.append(dict(seed=seed,condition=name,t=t,call=decision,ptr=item['step'],
                            formula_errors=int((mathcolumn(col)!=truth(0)).sum()),
                            proof=int(item['action']=='proved_minimal'),copy=copy,
                            mask=m['mask'],a=m['buttons'][0],b=m['buttons'][1],g0=m['g'][0],g1=m['g'][1],**z))
        log.append(dict(call=decision,**step))
        if mode=='adaptive':copy|=m['mask']
    test=Frame(seed,rng(seed,6),2048,col,mode,copy,True)
    results=[]
    for drop in ('full','fixed','first','second','same','other','flip_signal','shuffle','restore','noop','untrained'):
        p=dict(m,mask=0) if drop=='restore' else dict(m,buttons=[0,0]) if drop=='noop' else blank() if drop=='untrained' else m
        zz=measure(test,p,drop)
        results.append(dict(seed=seed,condition=name,intervention=drop,copy=copy,**zz))
    return history,results,log

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--workers',type=int,default=4)
    p.add_argument('--out',type=Path,default=ROOT/'trial_choice')
    p.add_argument('--seeds',type=int,default=32)
    p.add_argument('--rounds',type=int,default=72)
    p.add_argument('--arms',default='clean replay live null adaptive four constant coin cap3 no_handles')
    a=p.parse_args()
    folder=a.out
    folder.mkdir(exist_ok=True,parents=True)
    names=a.arms.split()
    jobs=[(i,c,a.rounds) for i in range(a.seeds) for c in names]
    hist=[];end=[];policies={}
    with ProcessPoolExecutor(a.workers) as pool:
        for (i,c,_),(h,z,m) in zip(jobs,pool.map(solve,jobs)):
            hist+=h;end+=z;policies[f'{i}_{c}']=m
            if c==names[-1]:print('completed',i,flush=True)
    save(folder/'path.csv',hist);save(folder/'tests.csv',end)
    (folder/'policies.json').write_text(json.dumps(policies,separators=(',',':'))+'\n')
    (folder/'config.json').write_text(json.dumps({k:v for k,v in vars(a).items() if k not in ('workers','out')},indent=2)+'\n')
if __name__=='__main__':main()
