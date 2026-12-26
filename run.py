from model import *
from scipy.special import expit,logit

import pandas as pd
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
BASE=Path(__file__).resolve().parent
OUT=BASE/'results'
def make_case(seed,kind='paired'):
    g=np.random.default_rng([2605,seed])
    truth=g.choice(V,size=D,p=PR)
    independent=g.choice(V,size=D,p=PR)
    if kind=='twins':
        w=mat(truth)
        w[1,:]=w[0,:]; w[:,1]=w[:,0]; w[1,1]=0.
        truth=off(w)
    h=int(g.integers(H))
    alt=independent if kind=='unrelated' else truth
    base_b=SIGN[h]*alt[INV[h]]
    a=truth+g.normal(size=(R,D))*SD
    q=expit(base_b+g.normal(size=(R,D))*SD)
    b=logit(q)
    ma,mb=g.random((2,D))<.62
    coins=g.random((8,2,D))
    return truth,h,(a,b,ma,mb,coins)
def measures(y):
    # Action is signed stimulation of a source, chosen separately for each target.
    eligible=np.max(abs(y),axis=0)>=.05
    def evaluate(v):
        sel=np.argmax(np.abs(v),axis=0)
        j=np.arange(N)
        chosen=v[sel,j]
        payoff=np.sign(chosen)*y[sel,j]
        correct=(np.abs(chosen)>1e-10) & np.isclose(payoff,np.max(abs(y),axis=0),atol=1e-8)
        vector=np.where(eligible,correct.astype(float),np.nan)
        d=off(y)-off(v)
        return (float(np.nanmean(vector)) if eligible.any() else np.nan,
            float(np.sqrt(np.mean(d*d))),float(np.mean((np.max(abs(y),axis=0)-payoff)[eligible])) if eligible.any() else np.nan)
    return evaluate
def square(x):
    return mat(act(mat(x)))
def add_own(mask,noise,side,steps=4):
    m=mask.copy()
    for t in range(steps):
        if m.all():break
        m[np.argmax(np.where(~m,noise[t,side],-np.inf))]=True
    return m
def outputs(obs,true_h,state):
    a,b,ma,mb,coins=obs
    aa,bb=state['ma'],state['mb']
    r=state['raw']
    left=r[:R].mean(0)
    right=r[R:].mean(0)
    count=aa.astype(int)+bb[MAP[state['h']]].astype(int)
    single=off(mat((left+right)/np.maximum(count,1)))
    # Same observations and correspondence, pooled by one processor.
    assert np.allclose(single,state['final'],rtol=0,atol=1e-14)
    predictions={'merged':square(state['final']),
                 'single_pool':square(single),
                 'late_completed':square(state['merged']).mean(0),
                 'zero_first':square(r.mean(0)),
                 'late':(square(left)+square(right))/2,
                 'late10':square(r).mean(0),
                 'given_map':square(aligned(a,b,aa,bb,true_h)[1].mean(0)),
                 'no_alignment':square(aligned(a,b,aa,bb,0)[1].mean(0)),
                 'frozen':square(aligned(a,b,aa,bb,int(state['p0'].argmax()))[1].mean(0)),
                 'no_b':square(left),
                 'no_a':square(SIGN[true_h]*(b.mean(0)*bb)[MAP[true_h]]),
                 'alone_a':square(a.mean(0)*add_own(ma,coins,0)),
                 'alone_b':square(SIGN[true_h]*(b.mean(0)*add_own(mb,coins,1))[MAP[true_h]])}
    # Decode local sensors on the evaluation side, never disclose that key to the matching routine.
    return predictions
def cross_mask(truth,h,ma,mb):
    # Test-only. A unique nonzero two-step path, one leg exclusive to each side.
    t=mat(truth!=0)
    aa=mat(ma); bb=mat(mb[MAP[h]])
    a=t & aa & ~bb
    b=t & bb & ~aa
    return (t.astype(int)@t.astype(int)==1)&((a@b)|(b@a))&~t&~np.eye(N,dtype=bool)
def score(seed,kind='paired',detail=False):
    truth,h,obs=make_case(seed,kind)
    a,b,ma,mb,coins=obs
    y=square(truth)
    evaluate=measures(y)
    rows=[]; logs=[]; paths=[]; trace=[]; saved={}
    def record(name,f,state):
        rows.append((seed,kind,name,*evaluate(f)))
    main=run(*obs)
    pred=outputs(obs,h,main)
    for name,f in pred.items():record(name,f,main)
    available=[('active',main),('start',run(*obs,steps=0)),('random',run(*obs,mode='random'))]
    if kind=='paired':available+=[('a_only',run(*obs,mode='a_only')),('b_only',run(*obs,mode='b_only'))]
    for name,r in available:
        g=r['h']
        f=square(r['final'])
        if name!='active':record(name,f,r)
        qs=[a['query'][0] for a in r['trace'] if a['query'] is not None]
        switched=sum(i!=j for i,j in zip(qs,qs[1:]))
        logs.append((seed,kind,name,h,g,int(h==g),float(np.mean(ORDER[h]==ORDER[g])),int(TRANS[h]==TRANS[g]),int(SIGN[h]==SIGN[g]),
                     float(r['p'][g]),int(len(qs)),switched,qs.count(0),np.linalg.norm(r['final']-truth)/np.sqrt(D)))
        if name=='active':
            for rec in r['trace']:
                role,edge=rec['query'] if rec['query'] is not None else (-1,-1)
                trace.append((seed,kind,rec['step'],rec['h'],rec['conf'],role,edge))
    if kind=='paired':
        mask=cross_mask(truth,h,main['ma'],main['mb'])
        zero=(abs(y)<1e-12)&~np.eye(N,dtype=bool)
        for name in ('merged','zero_first','late','late10','late_completed','given_map','no_alignment','no_a','no_b'):
            f=pred[name]
            good=(np.sign(f)==np.sign(y))&(abs(f)>=.05)
            paths.append((seed,name,int(mask.sum()),int((mask&good).sum()),int(zero.sum()),int((zero&(abs(f)>=.05)).sum())))
    if detail:
        raw=main['raw']
        saved={'seed':seed,'true_h':h,'h':main['h'],'permutation':ORDER[main['h']].tolist(),'transpose':bool(TRANS[main['h']]),'polarity':int(SIGN[main['h']]),
               'source':mat(truth).tolist(),'a':mat(raw[:R].mean(0)).tolist(),'b_merged':mat(raw[R:].mean(0)).tolist(),
               'b_probability':mat(expit(b.mean(0))*main['mb']).tolist(),
               'observed_a':mat(main['ma']).tolist(),'observed_b':mat(main['mb'][MAP[main['h']]]).tolist(),
               'aligned_observations':mat(main['merged']).tolist(),'final_logos':mat(main['final']).tolist(),'trace':main['trace'],
               'two_step':y.tolist(),'cross_paths':np.argwhere(cross_mask(truth,h,main['ma'],main['mb'])).tolist(),
               'predict':{k:v.tolist() for k,v in pred.items()}}
    return rows,logs,paths,trace,saved
def job(v):
    return score(*v)
def compute():
    OUT.mkdir(exist_ok=True)
    tasks=[(s,'paired') for s in range(512)]+[(s,k) for s in range(256) for k in ('unrelated','twins')]
    with ProcessPoolExecutor(4) as pool:
        res=list(pool.map(job,tasks,chunksize=5))
    tables=[('decision','seed kind arm accuracy rmse regret'),('matches','seed kind mode true_h inferred_h exact node direction polarity confidence queries switches a_queries structure_rmse'),
      ('path','seed arm n hits zeros false_positive'),('trace','seed kind step estimated_h confidence side edge')]
    for idx,(label,cols) in enumerate(tables):
        df=pd.DataFrame([row for item in res for row in item[idx]],columns=cols.split())
        df.to_csv(OUT/(label+'.csv.gz'),index=False,compression=dict(method='gzip',mtime=0))
        print(label,len(df),flush=True)
if __name__=='__main__':compute()
