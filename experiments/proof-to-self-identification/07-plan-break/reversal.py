"""Follow-up. The same actor experiences a change with no context flag.
Its state, optimizer, baseline, rewards and random generator continue throughout."""
from train import *
def trajectory(out,rep):
    raw=json.loads((out/'block.json').read_text())['train']
    lookup=np.array([sum(raw[k][0][(word>>k)&1] for k in range(8)) for word in range(256)])
    _,rule=lab.get_prior()[rep]
    rng=np.random.default_rng(620000+rep)
    check=lab.prepare(lab.cohort(np.random.default_rng(980077+rep),512),lookup)
    agent=Actor(rule['decoder'],RATES['main'])
    rows=[]
    for phase,env in enumerate(['replay','live','replay']):
        for t in range(STEPS+1):
            if t:
                b=lab.prepare(lab.cohort(rng,BATCH),lookup)
                r=agent.plan(b['st'])
                s0,s1=lab.scores(b)
                u=agent.act(b['st'],s0,s1,rng.random((BATCH,8)))
                ret=lab.operate(b,r,u,s0,s1,lookup,env)
                agent.update(ret['total'])
            if not t%50:
                r=agent.plan(check['st'])
                s0,s1=lab.scores(check,0)
                u=agent.act(check['st'],s0,s1)
                ret=lab.operate(check,r,u,s0,s1,lookup,env)
                rows.append(dict(rep=rep,phase=phase,world=env,batch=t,n=len(r),
                    changed=int(np.any(u!=r,axis=1).sum()),good=int(ret['good'].sum()),total=int(ret['total'].sum())))
        if phase==0:
            original=json.loads((out/f'policy_{rep}.json').read_text())[0]
            assert original['w']==agent.w.round(10).tolist()
    return rows
def reversal(out,workers=4):
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=workers) as pool:
        jobs=[pool.submit(trajectory,out,rep) for rep in range(8)]
        rows=[v for j in jobs for v in j.result()]
    table(out/'switch_seeds.csv',rows)
    summary=[]
    for row in rows[:42]:
        subset=[k for k in rows if k['phase']==row['phase'] and k['batch']==row['batch']]
        summary.append(dict(phase=row['phase'],world=row['world'],batch=row['batch'],
                     **{v:sum(k[v] for k in subset) for v in ['n','changed','good','total']}))
    table(out/'switch.csv',summary)
if __name__=='__main__':reversal(ROOT/'results')
