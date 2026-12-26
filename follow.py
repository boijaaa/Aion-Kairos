from run import *
def test(x):
    seed,kind=x
    truth,h,obs=make_case(seed,kind)
    a,b,ma,mb,coins=obs
    y=square(truth)
    ev=measures(y)
    rows=[]
    for name in ('start','active','random','cover','switch'):
        runstate=run(*obs,mode=name,steps=0 if name=='start' else 4)
        g=runstate['h']
        aa=runstate['ma'];bb=runstate['mb']
        with_partner=square(runstate['final'])
        own=square(a.mean(0)*aa)
        alone_b=square(SIGN[h]*(b.mean(0)*bb)[MAP[h]])
        accepted=runstate['log_bf']>np.log(19)
        confident=runstate['p'][g]>=.9
        gain=ev(with_partner)[0]
        base=ev(own)[0]
        response=ev(alone_b)[0]
        hyp=off(mat(truth)[np.ix_([1,0,2,3,4,5],[1,0,2,3,4,5])])
        if kind=='twins':assert np.array_equal(truth,hyp)
        same_structure=bool(np.array_equal(truth,SIGN[h]*SIGN[g]*truth[INV[h]][MAP[g]])) if kind!='unrelated' else False
        ids=[r['query'][0] for r in runstate['trace'] if r['query'] is not None]
        phases=['U' if r['conf']<.9 else 'C' for r in runstate['trace'][:-1]]
        n_unknown=int((~aa&~bb[MAP[h]]).sum()) if kind!='unrelated' else None
        rows.append((seed,kind,name,g,h,g==h,same_structure,n_unknown,runstate['log_bf'],runstate['p'][g],accepted,confident,
                     gain,base,response,gain if accepted else base,gain if confident else base,''.join('AK'[i] for i in ids) or 'none',''.join(phases) or 'none',
                     ev(with_partner)[1], ev(with_partner)[2]))
    return rows
def main():
    tasks=[(s,k) for s in range(512,1024) for k in ('paired','unrelated')]+[(s,'twins') for s in range(512,768)]
    with ProcessPoolExecutor(4) as pool:
        res=list(pool.map(test,tasks,chunksize=6))
    names='seed kind mode inferred_h true_h exact equivalent unknown log_bf confidence accept confident accuracy own partner gate_accuracy conf_accuracy who phase rmse regret'
    df=pd.DataFrame([row for item in res for row in item],columns=names.split())
    df.to_csv(OUT/'follow.csv.gz',index=False,compression=dict(method='gzip',mtime=0))
    print(len(df))
    print(df.groupby(['kind','mode'])[['accuracy','own','gate_accuracy','exact','equivalent','unknown','accept','confident']].mean().round(4))
if __name__=='__main__':main()
