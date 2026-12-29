"""Post-hoc diagnostic. Keep the learned plan and only extend the trailing
search after an abstention. No fitting on test examples."""
from run import *
def longer(plan):
    used={(q['u'],q['a'],q['m']) for q in plan['steps']}
    order=sorted(range(len(plan['quality'])),key=lambda u:-plan['quality'][u])
    extra=[dict(u=u,**q) for u in order for q in plan['rules'] if (u,q['a'],q['m']) not in used]
    return plan['steps']+extra
def evaluate_tail(out):
    anchors=json.loads((out/'anchor.json').read_text())
    tasks=json.loads((out/'tasks.json').read_text())
    scores,raw=bm.compile_losses(tasks)
    rows=[];details=[];counts=[]
    for rep in range(REPS):
        plan=json.loads((out/'plans'/f'{rep}.json').read_text())
        layout=plan['layout']
        steps=longer(plan)
        orient=anchors[rep]['main']
        for kind in ['test','new']:
            wd=lab.build(rep,scores['test'],512,kind)
            start,target,mask,truth,delta=wd
            replies=lab.readouts(wd,layout,list(range(49)),raw['test'])
            cache=views(replies,plan['times'])
            ans=apply(steps,cache)
            # If the effective state has the same lower byte at every selected
            # pair, there is no recorded movement visible to these local tests.
            silent=np.all(np.stack([((delta[:,s]^delta[:,t])&255)==0 for s,t in plan['times']]),axis=0)
            assert np.array_equal(ans[:,0]<0,silent)
            for cap in [32,48,64,96,128,len(steps)]:
                called=np.minimum(ans[:,1],cap)
                pred=np.where((ans[:,0]>=0)&(ans[:,1]<=cap)&(orient>=0),ans[:,0]^orient,-1)
                ok=pred==truth
                rows.append(dict(split=kind,rep=rep,cap=cap,n=len(ok),correct=int(ok.sum()),
                        wrong=int(((pred>=0)&~ok).sum()),hold=int((pred<0).sum()),
                        both=int((ok[::2]&ok[1::2]).sum()),queries=int(called.sum())))
            for i,(v,k) in enumerate(ans):
                if kind!='test':continue
                details.append(dict(rep=rep,case=i//2,truth=int(truth[i]),pred=int(v^orient) if v>=0 else -1,
                     calls=int(k),main_steps=len(plan['steps']),silent=int(silent[i])))
    table(out/'extended_cases.csv',details)
    table(out/'extended_seeds.csv',rows)
    table(out/'extended.csv',aggregate(rows,['split','cap'],['n','correct','wrong','hold','both','queries']))
if __name__=='__main__':evaluate_tail(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'results')
