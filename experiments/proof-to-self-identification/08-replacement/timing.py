"""Follow-up: a different output-table update using identical rollout budget."""
from run import *
def timing_one(out,rep):
    raw=load(out/'block.json')['train']
    lookup=np.array([sum(raw[k][0][(w>>k)&1] for k in range(8)) for w in range(256)])
    api=Access(rep,382170+rep,lookup,N)
    random=np.random.default_rng(305688+rep)
    policy=oldmodel(rep);seq=[dict(policy=policy)]
    for t in range(1,ROUNDS+1):
        api.world='replay' if t<=cutoff(rep) else 'retain'
        policy,losses=step(policy,api,random,4,OPT,joint=True)
        seq.append(dict(policy=policy,losses=losses))
    return seq
def timing(out,workers=4):
    with ProcessPoolExecutor(max_workers=workers) as pool:
        js=[pool.submit(timing_one,out,i) for i in range(8)]
        trained=[j.result() for j in js]
    dump(out/'joint_models.json',trained)
    sc,block=benchmark.compile_losses(load(out/'tasks.json'))
    bb=np.array(block['test'],dtype=np.uint8);tab=np.array(sc['test'],dtype=np.int64)
    trajectory=[]
    for rep,(dev,model) in enumerate(get_prior()):
        b=complete(rep,evaluation(rep,24,512,dev,model,bb,tab),np.random.default_rng(603400+24*123+rep))
        for t,item in enumerate(trained[rep]):
            p=item['policy'];rel=t-cutoff(rep)
            q=run(rep,b,p,'replay' if rel<=0 else 'retain')
            trajectory.append(dict(rep=rep,condition='joint',t=t,relative=rel,**explain(rep,p),**stats(b,q)))
    rows(out/'joint_trace.csv',trajectory)
if __name__=='__main__':timing(ROOT/'results')
