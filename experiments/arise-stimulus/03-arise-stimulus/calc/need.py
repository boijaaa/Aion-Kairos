"""Exploratory, score only after every decision; no oracle input to agents."""
from sim import *
def check(seed,within):
    rng=np.random.default_rng(seed)
    model=fit(rng)
    if within:rng=np.random.default_rng(50000+seed)
    rules,perm,truth,order,obs=sample(rng,4800,within)
    top,_,g=rank(obs,np.where(obs,truth,-1),rng)
    choices,flags,_=act(model,g,top,rng)
    # Only the evaluator enumerates the other candidates' held-out performance.
    score=((H[top]==truth[:,None,:])&(obs[:,None,:]==0)).sum(axis=2)
    base=score[np.arange(len(g)),choices['solo']]
    delta=score[np.arange(len(g)),choices['free']]-base
    gap=score.max(axis=1)-base
    ask=flags['free'].astype(bool)
    assert not np.any(delta[~ask]) and np.all(delta<=gap)
    return dict(context='resampled' if within else 'original',seed=seed,n=len(g),asked=ask.sum(),
        room=(gap>0).sum(),asked_room=(ask&(gap>0)).sum(),asked_no_room=(ask&(gap==0)).sum(),
        missed_room=(~ask&(gap>0)).sum(),better=(delta>0).sum(),same_if_asked=(ask&(delta==0)).sum(),
        worse=(delta<0).sum(),net=delta.sum(),potential=gap.sum(),solo_hits=base.sum())
if __name__=='__main__':
    rows=[check(seed,w) for w in [False,True] for seed in range(7310,7320)]
    out=[]
    with (folder/'grouped.csv').open(encoding='utf-8-sig') as fp:
        records=list(csv.DictReader(fp))
    for c in ('original','resampled'):
        z=dict(context=c,**{k:sum(r[k] for r in rows if r['context']==c) for k in list(rows[0])[2:]})
        m=next(r for r in records if r['context']==c and r['mode']=='free')
        assert all(int(m[k])==z[k] for k in ('net','asked','n'))
        assert int(m['correct'])==z['solo_hits']+z['net']
        assert z['asked']==z['better']+z['same_if_asked']+z['worse']
        print(z,flush=True);out.append(z)
    write('need_runs.csv',rows);write('need.csv',out)
