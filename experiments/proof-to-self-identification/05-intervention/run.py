"""No external calls. All fitted schedules are fixed before naming or scoring."""
import os
for var in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS']:
    os.environ[var]='1'
from pathlib import Path
from random import Random
import json,hashlib,csv,sys
from collections import Counter,defaultdict
from itertools import combinations
from statistics import mean
import numpy as np
import benchmark as bm
import lab,discover
ROOT=lab.ROOT
N=1024
K=24
REPS=8

def dump(f,x):
    f.write_bytes((json.dumps(x,indent=1,sort_keys=True)+'\n').encode())
def table(f,rows):
    with f.open('w',encoding='utf8',newline='') as h:
        w=csv.DictWriter(h,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def apply(steps,cache):
    return np.array([discover.ask(steps,lambda u,a,m:cache[u][i,a,m].tolist()) for i in range(len(cache[0]))],dtype=int)
def single(rules,u=0):return [dict(u=u,**q) for q in rules]
def windows(rep):
    r=Random(167324+rep)
    t=r.sample(list(combinations(range(49),2)),K)
    return [list(pair)[::r.choice([-1,1])] for pair in t]
def views(y,times):
    return [np.ascontiguousarray(y[...,i:j+1] if j==i+1 else np.stack((y[...,i],y[...,j]),axis=-1)) for i,j in times]
def scramble_train(y,rep):
    # One pair per history, with times varying across histories.
    r=Random(65812+rep)
    x=np.empty(y.shape[:-1]+(2,),np.uint8)
    for i in range(len(y)):
        t,u=r.sample(range(49),2)
        x[i,:,:,0]=y[i,:,:,t]
        x[i,:,:,1]=y[i,:,:,u]
    return x

def fit(rep,train,layout,raw,ts):
    y=lab.readouts(train,layout,list(range(49)),raw)
    windows_data=views(y,ts)
    plan=discover.plan(windows_data)
    base=discover.discover(views(y,[[0,48]])[0])
    mix=discover.discover(scramble_train(y,rep))
    plan.update(end=single(base[0]),mixed=single(mix[0]),times=ts,layout=layout,rep=rep)
    return plan

def random_oracle(layout,ts,delta,rep,horizon):
    # Random without replacement from K*48*8. Give an oracle the proper
    # direction and comparison if a diagnostic response is encountered.
    r=Random(12831+rep)
    results=[]
    for d in delta[::2]:
        hit=horizon+1
        for i,v in enumerate(r.sample(range(len(ts)*384),horizon),1):
            u,v=divmod(v,384);a,m=divmod(v,8)
            if lab.useful(layout,a,m)<0:continue
            s,t=ts[u];bit=layout[1][m]
            if ((int(d[s])^int(d[t]))>>bit)&1:
                hit=i;break
        results.extend([hit,hit])
    return np.asarray(results)
def evaluate(out):
    out.mkdir(exist_ok=True,parents=True)
    (out/'plans').mkdir(exist_ok=True)
    tasks=bm.make()
    scores,raw=bm.compile_losses(tasks)
    dump(out/'tasks.json',tasks)
    dump(out/'block_losses.json',raw)
    assert hashlib.sha256((ROOT/'previous'/'traces.csv').read_bytes()).hexdigest()=='959b23a0a642cd09878d3cb115f1118b8a85efd119ae39248a27512f1050cf9e'
    by_seed=[];cases=[];anchorlog=[];extra=[];budgets=[];checks=[]
    for rep in range(REPS):
        layout=lab.panel(rep)
        ts=windows(rep)
        train=lab.build(rep,scores['train'],N,'train')
        plan=fit(rep,train,layout,raw['train'],ts)
        # This file is written before any calibration and holdout evaluation.
        dump(out/'plans'/f'{rep}.json',plan)
        ref=plan['ref']
        steps=plan['steps']; fixed=plan['end']; mixed=plan['mixed']
        anchor=lab.build(rep,scores['train'],1,'anchor')
        ya=lab.readouts(anchor,layout,list(range(49)),raw['train'])
        ac=views(ya,ts)
        ae=views(ya,[[0,48]])
        main_anchor=int(apply(steps,ac)[0,0])
        end_anchor=int(apply(fixed,ae)[0,0])
        mix_anchor=int(apply(mixed,ae)[0,0])
        anchorlog.append(dict(rep=rep,truth=0,main=main_anchor,end=end_anchor,mixed=mix_anchor,
                              initial=int(anchor[0][0]),target=int(anchor[1][0]),mask=int(anchor[2][0]),
                              delta=anchor[-1][0].tolist()))
        def audit(qs):
            correct=[q for q in qs if lab.useful(layout,q['a'],q['m'])>=0]
            contrast=[q for q in correct if sorted(q['hit'])==[[0,4],[4,0]]]
            alignment=[lab.useful(layout,q['a'],q['m'])^q['vote'] for q in contrast]
            return len(qs),len(correct),len(contrast),max(Counter(alignment).values(),default=0)
        da=audit(plan['rules']);ma=audit(mixed)
        checks.append(dict(rep=rep,ref=ref,t0=ts[ref][0],t1=ts[ref][1],quality=plan['quality'][ref],
            retained=da[0],matched=da[1],contrast=da[2],aligned=da[3],n_queries=len(steps),
            moments_used=len(set(q['u'] for q in steps)),train_unresolved=plan['unresolved'],
            mixed_retained=ma[0],mixed_matched=ma[1],mixed_contrast=ma[2],mixed_aligned=ma[3],
            main_orientation=main_anchor,end_orientation=end_anchor,mixed_orientation=mix_anchor))
        for kind in ['test','new','stress']:
            wd=lab.build(rep,scores['test'],512,kind)
            start,target,gauge,truth,delta=wd
            take=lab.readouts(wd,layout,list(range(49)),raw['test'])
            cache=views(take,ts)
            ep=views(take,[[0,48]])
            # Scores from the previous trajectories and their operating modes
            # are not available to discover.py.
            st=apply(steps,cache)
            ed=apply(fixed,ep)
            mx=apply(mixed,ep)
            ds=dict(main=(st,main_anchor),end=(ed,end_anchor),mixed=(mx,mix_anchor))
            if kind=='test':
                # Mirror the physically anonymous sites, preserve all readouts.
                mirror=(start,target,gauge^start,1-truth,delta)
                for alt in ['mirror','off','toggle']:
                    x=lab.readouts(mirror if alt=='mirror' else wd,layout,list(range(49)),raw['test'],alt)
                    if alt=='mirror': assert np.array_equal(take,x)
                    else: assert np.array_equal(x[::2],x[1::2])
                    ds[alt]=(apply(steps,views(x,ts)),main_anchor)
                # Keep the observed count pairs but scramble the intervention
                # or reading address at deployment only.
                r=Random(193487+rep)
                for label,key,sz in [('buttons','a',48),('meters','m',8)]:
                    ids=r.sample(range(sz),sz)
                    ds[label]=(apply([{**q,key:ids[q[key]]} for q in steps],cache),main_anchor)
                r=Random(88731+rep)
                # Anonymous addresses and no noise in training. For this stress
                # test, independently invert each requested reading with p=.01.
                def noisy(i,u,a,m):
                    return [4-v if r.random()<.01 else v for v in cache[u][i,a,m].tolist()]
                ds['noise_1pct']=(np.asarray([discover.ask(steps,lambda u,a,m:noisy(i,u,a,m)) for i in range(len(truth))]),main_anchor)
            for condition,(pr,orient) in ds.items():
                labtruth=1-truth if condition=='mirror' else truth
                use=pr[:,0]>=0
                pred=np.where(use & (orient>=0),pr[:,0]^orient,-1)
                correct=int((pred==labtruth).sum());hold=int((pred<0).sum())
                correct_raw=int((pr[:,0]==labtruth).sum())
                # Label-invariant check: twins yield two different, nonempty codes.
                separate=int(np.sum((pr[0::2,0]!=pr[1::2,0])&use[::2]&use[1::2]))
                by_seed.append(dict(split=kind,rep=rep,condition=condition,n=len(truth),correct=correct,
                    wrong=len(truth)-hold-correct,hold=hold,raw=correct_raw,raw_hold=int((~use).sum()),
                    pairs_separated=separate,queries=int(pr[:,1].sum())))
            if kind!='test':continue
            random_hit=random_oracle(layout,ts,delta,rep,64)
            for cap in [1,2,4,6,8,12,16,24,32,48,64]:
                for name,(pr,orient) in [('main',(st,main_anchor)),('end',(ed,end_anchor)),('random_oracle',(None,None))]:
                    if pr is None:
                        calls=np.minimum(random_hit,cap)
                        pred=np.where(random_hit<=cap,truth,-1)
                    else:
                        calls=np.minimum(pr[:,1],cap)
                        pred=np.where((pr[:,0]>=0)&(pr[:,1]<=cap)&(orient>=0),pr[:,0]^orient,-1)
                    budgets.append(dict(rep=rep,cap=cap,method=name,n=len(pred),correct=int((pred==truth).sum()),
                        wrong=int(((pred>=0)&(pred!=truth)).sum()),hold=int((pred<0).sum()),queries=int(calls.sum())))
            for i in range(len(truth)):
                v0=int(start[i]^target[i])&255
                vd=int(delta[i,-1])&255
                l0=4*v0.bit_count();l1=4*(v0^vd).bit_count()
                v,k=map(int,st[i]);z,h=map(int,ed[i])
                q=steps[k-1] if k else None
                s,t=ts[q['u']] if q else (-1,-1)
                row=dict(rep=rep,case=i//2,truth=int(truth[i]),mask=int(gauge[i]),loss0=l0,loss48=l1,net=vd,
                    code=v,calls=k,orient=main_anchor,pred=(v^main_anchor if min(v,main_anchor)>=0 else -1),
                    endcode=z,endcalls=h,endpred=(z^end_anchor if min(z,end_anchor)>=0 else -1),
                    last_t=s,last_u=t,button=q['a'] if q else -1,meter=q['m'] if q else -1,random_hit=random_hit[i])
                cases.append(row)
        print('completed',rep,checks[-1],flush=True)
    dump(out/'anchor.json',anchorlog)
    table(out/'cases.csv',cases)
    table(out/'seeds.csv',by_seed)
    table(out/'discovery.csv',checks)
    table(out/'by_budget.csv',budgets)
    summary=aggregate(by_seed,['split','condition'],['n','correct','wrong','hold','raw','raw_hold','pairs_separated','queries'])
    table(out/'summary.csv',summary)
    table(out/'curve.csv',aggregate(budgets,['method','cap'],['n','correct','wrong','hold','queries']))
    subgroups=[]
    for group,cond in [('all',lambda r:True),('loss_changed',lambda r:r['loss0']!=r['loss48']),
         ('tied_different',lambda r:r['loss0']==r['loss48'] and r['net']!=0),('tied_identical',lambda r:r['net']==0)]:
        rows=[r for r in cases if cond(r)]
        subgroups.append(dict(group=group,n=len(rows),pairs=len(rows)//2,
          end_both=sum(a['endpred']==0 and b['endpred']==1 for a,b in zip(rows[::2],rows[1::2])),
          main_both=sum(a['pred']==0 and b['pred']==1 for a,b in zip(rows[::2],rows[1::2])),
          **{c+'_'+key:sum(f(r[c],r['truth']) for r in rows) for c in ['endpred','pred']
             for key,f in [('ok',lambda v,y:v==y),('hold',lambda v,y:v<0),('wrong',lambda v,y:v>=0 and v!=y)]}))
    table(out/'subgroups.csv',subgroups)

def aggregate(rows,keys,metrics):
    groups=defaultdict(Counter)
    for row in rows:groups[tuple(row[x] for x in keys)].update({k:row[k] for k in metrics})
    result=[]
    for key,c in groups.items():
        result.append({**dict(zip(keys,key)),**{k:c[k] for k in metrics},
            'forced_expected':round((c['correct']+.5*c['hold'])/c['n'],8),
            'avg_queries':round(c['queries']/c['n'],6)})
    return result
if __name__=='__main__':
    evaluate(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'results')
