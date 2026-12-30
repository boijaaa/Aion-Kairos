from sim import *
def extra_act(model,g,top,rng):
    a=np.arange(len(g))
    solo=np.array([model[j]['solo'] for j in g],dtype=int)
    modes={k:solo.copy() for k in ('main','free','free_mix','free_inv','free_local','solo')}
    asking={k:0 for k in modes}
    for j,m in model.items():
        mask=a[g==j];p=m['proposal'];q=p['question']
        if not len(mask) or q is None or m['gain']<=0:continue
        tables=H[top[mask]]
        answer=peer.answer(tables,q)
        local=np.array([alternative(q,t) for t in tables])
        assert np.array_equal(answer,local)
        bits={'free':answer,'free_mix':rng.permutation(answer),'free_inv':~answer,'free_local':local}
        if m['ask']:bits['main']=answer
        for k,value in bits.items():
            modes[k][mask]=np.take(np.array(p['ranks']),value.astype(int))
            if k!='free_local':asking[k]+=len(mask)
    assert np.array_equal(modes['free'],modes['free_local'])
    return modes,asking
def compare(seed,train,families,context,within=False):
    rng=np.random.default_rng(seed)
    model=fit(rng,train)
    n=4800
    if within:rng=np.random.default_rng(50000+seed)
    rules,perm,_,order,obs=sample(rng,n,within)
    rules=np.asarray(families)[rules if within else rules-4]
    truth=W[rules,perm]
    top,_,g=rank(obs,np.where(obs,truth,-1),rng)
    modes,asking=extra_act(model,g,top,rng)
    hits={k:((H[top[np.arange(n),v]]==truth)&(obs==0)) for k,v in modes.items()}
    records=[]
    for k,h in hits.items():
        ref=hits['solo']
        records.append(dict(context=context,seed=seed,held=''.join(str(i+1) for i in families),mode=k,n=n,asked=asking[k],tested=n*8,correct=int(h.sum()),fix=int((h&~ref).sum()),broken=int((ref&~h).sum()),net=int(h.sum()-ref.sum())))
    return records
def run():
    total=[];train=(0,1,2,3)
    for seed in range(7310,7320):
        total.extend(compare(seed,train,(4,5),'original'))
        total.extend(compare(seed,train,train,'resampled',True))
    orig={ (int(r['seed']),r['mode']):int(r['correct']) for r in csv.DictReader((folder/'runs.csv').open(encoding='utf-8-sig')) }
    for r in total:
        if r['context']=='original' and r['mode'] in ['solo','main','free']:assert r['correct']==orig[r['seed'],r['mode']]
    for held in itertools.combinations(range(6),2):
        train=tuple(i for i in range(6) if i not in held)
        assert not set(map(tuple,W[list(train)].reshape(-1,16)))&set(map(tuple,W[list(held)].reshape(-1,16)))
        for seed in range(7410,7413):total.extend(compare(seed,train,held,'other_split'))
    grouped=[]
    for key in sorted({(r['context'],r['held'],r['mode']) for r in total}):
        grp=[r for r in total if (r['context'],r['held'],r['mode'])==key]
        grouped.append(dict(context=key[0],held=key[1],mode=key[2],**{k:sum(r[k] for r in grp) for k in ('n','asked','tested','correct','fix','broken','net')}))
    write('diagnostics.csv',total);write('grouped.csv',grouped)
    for r in grouped:
        if r['context']!='other_split' or r['mode']=='main':print(*r.values())
if __name__=='__main__':run()
