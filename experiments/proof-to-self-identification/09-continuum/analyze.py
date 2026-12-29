"""Frozen paired interventions. Evaluation only, never used to select a policy."""
from pathlib import Path
import json,csv,sys
from collections import defaultdict,Counter
from statistics import median
import numpy as np
from run import ROOT,measure,projections,success,save,Frame,rng,TRAJ,W,ALL
from components.selection import encode

def read(d,name):
    with (d/name).open(encoding='utf8') as f:
        for r in csv.DictReader(f):
            yield {k:v if k in ('condition','intervention') else (v if v=='-' else float(v) if '.' in v else int(v)) for k,v in r.items()}

def mechanism(seed,mode,m,copy,column,n):
    # The signal indicating WHICH register changed is held fixed across twins.
    # Both changes produce one error at onset. Before the next response only
    # the internal one remains. The scoreboard never sends a side label.
    f=Frame(seed,rng(seed,77),n,column,mode,copy,True)
    r=rng(seed,78)
    changed=r.integers(2,size=n,dtype='u1')
    place=r.integers(W,size=n)
    delta=np.zeros((n,W),dtype='u1')
    delta[f.ix,place]=1
    f.raw[:,:,:2]=0
    f.raw[f.ix,place,changed]=1
    f.addr_code=encode(f.raw,f.addr)
    rows=[]
    for block in ('full','fixed','first','second','same','flip_signal'):
        good=[]
        for j in range(2):
            f.h=changed^j
            f.run(m,block)
            desired=delta if j==0 else np.zeros_like(delta)
            response=f.response(f.v,m['g'])
            good.append(np.all(response==desired,axis=1))
        rows.append(dict(block=block,n=n,inside=int(good[0].sum()),outside=int(good[1].sum()),
                         paired=int((good[0]&good[1]).sum())))
    return rows

def summarize(folder):
    p=json.loads((folder/'policies.json').read_text())
    history=defaultdict(list);tests=defaultdict(dict)
    for x in read(folder,'path.csv'):history[x['condition'],x['seed']].append(x)
    for x in read(folder,'tests.csv'):tests[x['condition'],x['seed']][x['intervention']]=x
    records=[];paired=[];summary=[];costs=[]
    for (arm,seed),rows in history.items():
        m=p[f'{seed}_{arm}'][-1]['program']
        ab=tests[arm,seed]
        full=ab['full']
        first_proof=next((r['t'] for r in rows if r['proof']),-1)
        first_hit=next((r['t'] for r in rows if success(r)),-1)
        before=any(success(r) and r['t']<first_proof for r in rows)
        # Sufficient evidence in the frozen, matched intermediate batch.
        def breaking(r):
            return r['changed']>0 and success(r) and r['restore']>r['cost']
        valid=[r for r in rows if breaking(r) and r['proof'] and r['t']>first_proof]
        memory=(success(full) and full['changed']==0 and all(not success(ab[q]) for q in ('first','second')))
        # Test a harder necessity criterion using a fresh batch: removing
        # either measurement must take a policy below 60% identification.
        strong=memory and all(ab[q]['hits']*10<6*full['n'] for q in ('first','second'))
        direct=(success(full) and full['changed']>0 and full['cost']<ab['restore']['cost'])
        row=dict(condition=arm,seed=seed,proof_step=first_proof,first_use=first_hit,early=int(before),
                 success=int(success(full)),memory=int(memory),strong=int(strong),direct=int(direct),
                 post_break=len(valid),ever_break=int(any(map(breaking,rows))),
                 chain=int(bool(valid) and memory),strict=int(bool(valid) and strong and not before),
                 first_final=next(i for i,v in enumerate(p[f'{seed}_{arm}']) if v['program']==m),
                 final_before=int(any(t<first_proof and k['program']==m for t,k in enumerate(p[f'{seed}_{arm}']))),
                 copy_lines=full['copy'].bit_count(),changed=full['changed'],fee=full['fee'],
                 at_proof=int(first_proof>=0 and success(rows[first_proof])),
                 formula_errors=rows[-1]['formula_errors'])
        row.update(proved=int(first_proof>=0),joint=int(first_proof>=0 and success(full)),
                   later=int(first_proof>=0 and first_hit>first_proof and success(full)),
                   same_time=int(first_hit==first_proof>=0 and success(full)),
                   math_calls=sum(r.get('call')==0 for r in rows))
        records.append(row)
        column='0x0' if arm=='constant' else TRAJ[16 if arm=='four' else -1]['column']
        if 'ptr' in rows[-1] and arm!='constant':column=TRAJ[rows[-1]['ptr']]['column']
        mode=arm if arm in ('clean','replay','live','null') else 'adaptive'
        for loc in mechanism(seed,mode,m,full['copy'],column,512):
            paired.append(dict(condition=arm,seed=seed,**loc))
    for arm in dict.fromkeys(z['condition'] for z in records):
        sel=[r for r in records if r['condition']==arm]
        cases=[ab for (c,s),ab in tests.items() if c==arm]
        for key in cases[0]:
            group=[z[key] for z in cases]
            tot={k:sum(item[k] for item in group) for k in ('n','hits','miss','unused','wrong1','wrong2','perfect','cost','ties')}
            n=tot['n']
            costs.append(dict(condition=arm,intervention=key,**tot,
                error=round((tot['wrong1']+tot['wrong2'])/n,6),expense=round(tot['cost']/n,6)))
        cost=next(z for z in costs if z['condition']==arm and z['intervention']=='full')
        pairs=[r for r in paired if r['condition']==arm and r['block']=='full']
        time=[x['first_use'] for x in sel if x['first_use']>=0]
        summary.append(dict(condition=arm,seeds=len(sel),**{k:sum(r[k] for r in sel) for k in
          ('success','proved','joint','later','same_time','early','at_proof','final_before','ever_break','post_break','memory','strong','direct','chain','strict')},
          median_first=median(time) if time else '-',changes=sum(z['changed'] for z in sel),
          error=cost['error'],expense=cost['expense'],perfect=cost['perfect'],tests=cost['n'],
          paired=sum(r['paired'] for r in pairs),pairs=sum(r['n'] for r in pairs)))
    for name,rows in [('outcomes',records),('paired',paired),('summary',summary),('interventions',costs)]:save(folder/(name+'.csv'),rows)
    print((folder/'summary.csv').read_text())
if __name__=='__main__':summarize(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'results')
