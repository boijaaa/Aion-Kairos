from train import *
from collections import Counter,defaultdict
def pack(x):return np.packbits(x,axis=1,bitorder='little').reshape(-1)
def aggregate(rows,keys):
    grouped=defaultdict(Counter)
    for x in rows:
        grouped[tuple(x[k] for k in keys)].update({k:x[k] for k in ['n','changed','single','bits','good','ties','now','after','total']})
    return [dict(**dict(zip(keys,label)),**c) for label,c in grouped.items()]
def restore(out,rep):
    models=json.loads((out/f'policy_{rep}.json').read_text())
    agents={}
    for m in models:
        obj=Actor(m['decoder'],m['eta']);obj.w=np.array(m['w'])
        agents[m['config']]=obj
    return agents
def evaluate(out):
    tasks=json.loads((out/'tasks.json').read_text())
    scores,blocks=benchmark.compile_losses(tasks)
    block=np.array(blocks['test'],dtype=np.uint8)
    full=np.array(scores['test'],dtype=np.int64)
    lookup=full[:256]
    allrows=[];details=[];test_matrix=[]
    for rep,(dev,rule) in enumerate(lab.get_prior()):
        agents=restore(out,rep)
        actor=agents['main']
        for split,phase in [('test',15),('fresh',20)]:
            n=512
            b=lab.evaluation(rep,phase,n,dev,rule,block,full)
            r=actor.plan(b['st'])
            r.flags.writeable=False
            assert np.array_equal(r,b['d'])
            us=[]
            for show in [0,1]:
                s0,s1=lab.scores(b,show)
                us.append(actor.act(b['st'],s0,s1))
            masks=np.concatenate(us,axis=0)^np.tile(r,(2,1))
            rng=np.random.default_rng(77500+rep+phase*500)
            mixed=masks[rng.permutation(2*n)]
            assert np.array_equal(np.sort(pack(masks)),np.sort(pack(mixed)))
            randpos=np.zeros((n,8),dtype=np.uint8)
            randpos[np.arange(n),rng.integers(8,size=n)]=1
            for show in [0,1]:
                s0,s1=lab.scores(b,show)
                raw={k:v.act(b['st'],s0,s1) for k,v in agents.items()}
                assert np.array_equal(raw['main'],us[show])
                methods=[
                    ('learned','replay',raw['main']),
                    ('plan','replay',r),
                    ('random_timing','replay',mixed[n*show:n*(show+1)]^r),
                    ('always_one','replay',randpos^r),
                    ('post_blocked','blind',raw['main']),
                    ('live_zero_shot','live',raw['main']),
                    ('trained_live','live',raw['live']),
                    ('trained_blind','blind',raw['blind']),
                    ('small_update','replay',raw['small']),
                    ('shuffled_loss','replay',raw['shuffle'])]
                for label,w,u in methods:
                    ret=lab.operate(b,r,u,s0,s1,lookup,w)
                    lab.audit(b,rep,dev,rule,block,full,r,u,show,w,ret)
                    k=(u^r).sum(1)
                    allrows.append(dict(split=split,rep=rep,prior=show,method=label,n=n,
                       changed=int((k>0).sum()),single=int((k==1).sum()),bits=int(k.sum()),
                       **{v:int(ret[v].sum()) for v in ['good','now','after','total']},
                       ties=int(ret['tie'].sum())))
                if split=='test' or split=='fresh':
                    xv=pack(b['st']&1);yv=pack(b['st']>>1)
                    values=[xv,yv,pack(r),pack(b['slip']),s0,s1,b['h'],b['tie'],b['future'][:,0],b['future'][:,1]]
                    names=['first','second','plan','noise','score0','score1','self','tiecoin','future_i','future_e']
                    for label,w,u in methods:
                        values.append(pack(u));names.append(label)
                    for i,rec in enumerate(zip(*values)):
                        details.append(dict(split=split,rep=rep,case=i,prior=show,**dict(zip(names,map(int,rec)))))
        # Every possible local input under identical past scores. For each
        # possible prior score, count changed entries across the 8 x 4 table.
        for s in range(9):
            stim=np.tile(np.arange(4,dtype=np.uint8)[:,None],(1,8))
            side=np.full(4,s)
            y=actor.act(stim,side,side)
            switches=(y^actor.plan(stim)).sum(0)
            test_matrix.append(dict(rep=rep,tied_score=s,entries=int(switches.sum()),
                          per_slot=' '.join(str(int(v)) for v in switches)))
    table(out/'scores.csv',allrows)
    table(out/'trials.csv',details)
    table(out/'summary.csv',aggregate(allrows,['split','prior','method']))
    table(out/'joint.csv',aggregate(allrows,['split','method']))
    table(out/'ties.csv',test_matrix)
if __name__=='__main__':evaluate(ROOT/'results')
