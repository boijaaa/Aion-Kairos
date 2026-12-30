"""Post-hoc retest. No feature is added to the policy; only the training population is varied."""
from study import *
TRAIN={'repeat':['1','2','3','4'],'shift':['4','N017F','N035F','N0777'],'wide':[k for k in IDS if k not in ('5','6')]}
def count(k):
    i=np.flatnonzero((H==rules[k]).all(axis=1))
    assert len(i)==1
    return int(C[i[0]])
assert [count(k) for k in TRAIN['shift']]==[14,14,14,14]
def redo(pair):
    seed,condition=pair
    source=TRAIN[condition]
    assert '5' not in source and '6' not in source
    model=learn_model(seed,[IDS.index(x) for x in source])
    snap=dump(model)
    (LOG/'policies'/('%s_%s.json'%(seed,condition))).write_text(snap,encoding='utf-8')
    rng=np.random.default_rng([seed,555])
    t=Batch(rng,list(range(28)),28*2400,True)
    s=t.s
    req=model['choice'][s];s0=model['ranks'][s,NONE,0]
    selected,b=choose(model,s,req,t.top)
    pre=t.wrong(s0);post=t.wrong(selected)
    before=C[t.top[np.arange(len(s)),s0]]
    after=C[t.top[np.arange(len(s)),selected]]
    rows=[]
    for j,k in enumerate(IDS):
        z=t.kind==j
        r=dict(seed=seed,condition=condition,rule=k,training=int(k in source),flips=count(k),
            flips_before=before[z].sum(),flips_after=after[z].sum(),
            n_lower=int((after[z]<before[z]).sum()),n_higher=int((after[z]>before[z]).sum()))
        rows.append(stats(r,selected[z],req[z],post[z],s0[z],pre[z]))
    assert dump(model)==snap
    return rows
def main(workers=3):
    pairs=[(s,c) for s in range(8400,8410) for c in TRAIN]
    with cf.ProcessPoolExecutor(max_workers=workers) as ex:
        records=[r for rows in ex.map(redo,pairs) for r in rows]
    write('recheck',records)
    for c in TRAIN:
        a=[r for r in records if r['condition']==c and r['rule'] in ('5','6')]
        print(c,{k:int(sum(r[k] for r in a)) for k in ('n','ask','net','flips_before','flips_after','right')})
    a=[r for r in records if r['condition']=='repeat']
    for k in IDS:print(k,count(k),sum(int(r['net']) for r in a if r['rule']==k))
if __name__=='__main__':
    init_cache();main(int(sys.argv[1]) if len(sys.argv)>1 else 3)
