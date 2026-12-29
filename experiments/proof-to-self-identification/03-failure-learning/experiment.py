"""Failure-only adaptation, full reporting and matched-budget controls."""
import argparse,json,csv,sys
from pathlib import Path
from fractions import Fraction
from random import Random
from statistics import mean,median
from collections import Counter
import policy
from laboratory import (taskset,grade,triangle,errors,success_mask,H,WIRES,PRE,
                        PROBES,ORIGINAL,ALL,ROOT,transform,X,outcome)
ORDER=[ORIGINAL]+list(range(256))
NAMES=['train','test','novel','triangle']
def write(path,value):
    path.write_bytes((json.dumps(value,sort_keys=True,ensure_ascii=False,indent=1)+'\n').encode())
def table(path,rows):
    with path.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def check(v):
    if not v: raise ValueError('experiment invariant')

def fit(feedback,counts,sizes,actions,mode):
    x=[policy.profile(c,n,mode) for c,n in zip(counts,sizes)]
    return policy.learn(x,feedback,actions)
def prediction(tree,counts,sizes,mode):
    return [policy.predict(tree,policy.profile(c,n,mode)) for c,n in zip(counts,sizes)]
def subbinary(a):
    if a==ORIGINAL:return True
    return any(all(((a>>j)&1)==((a>>(j^k))&1) for j in range(8)) for k in [1,2,4])
def trial(out,capped):
    out.mkdir(exist_ok=True,parents=True)
    tasks=taskset()
    train=[e for e in tasks if e[0]=='train']
    check(len(set([t for p,k,t,m in tasks]))==len(tasks))
    w=grade(train,capped)
    n=len(train)
    def reject(win):
        return ((1<<len(ORDER))-1)^success_mask(win)
    loss=[reject(win) for win in w]
    sizes=[m.bit_count() for _,_,t,m in train]
    cnt=[errors(t,m) for _,_,t,m in train]
    # Frozen models use only the diagnostics + per-attempt rejection bits.
    models={m:fit(loss,cnt,sizes,ORDER,m) for m in ['flag','count']}
    models['two_input']=fit(loss,cnt,sizes,[a for a in ORDER if subbinary(a)],'count')
    models['blind_order']=policy.ranked_order(loss,ORDER)
    models['flat']=policy.learn([[] for _ in train],loss,ORDER,0)['action']
    write(out/'frozen.json',models)
    # Persist the exact feedback received by the optimizer.
    write(out/'feedback.json',dict(denominators=sizes,failures=cnt,
                                   rejected_configurations_hex=[hex(r) for r in loss]))
    # Alternative control for the analyst only: a constant-zero probe.
    density=[[Fraction(t.bit_count(),m.bit_count())] for _,_,t,m in train]
    dmodel=policy.learn(density,loss,ORDER)
    # Controls selected on training data only.
    shuffled=[]
    for s in range(32):
        r=Random(s+1817)
        perm=loss[:]
        r.shuffle(perm)
        shuffled.append(fit(perm,cnt,sizes,ORDER,'count'))
    # No exposure to the bit-triangle target or post-training formula correction.
    frozen=json.loads((out/'frozen.json').read_text())
    check(frozen==models)
    tr,raw=triangle()
    tasks=tasks+[tr]
    test=tasks[n:]
    wins=w+grade(test,capped)
    counts=cnt+[errors(t,m) for _,_,t,m in test]
    sizes=sizes+[m.bit_count() for _,_,t,m in test]
    labels=[a for a,b,t,m in tasks]
    preds={'original':[ORIGINAL]*len(tasks),'fixed':[models['flat']]*len(tasks)}
    for key in ['flag','count','two_input']:
        preds[key]=prediction(models[key],counts,sizes,'flag' if key=='flag' else 'count')
    preds['prevalence']=[policy.predict(dmodel,[Fraction(t.bit_count(),m.bit_count())]) for _,_,t,m in tasks]
    cx=[policy.profile(c,s,'count') for c,s in zip(counts,sizes)]
    ctrl=[[policy.predict(tree,x) for x in cx] for tree in shuffled]
    def correct(p,i): return int(p[i] in wins[i])
    order=models['blind_order']
    groups=[(p,[i for i,x in enumerate(labels) if x==p]) for p in NAMES]
    groups+=[(a+'_'+b,[i for i,(p,k,t,m) in enumerate(tasks) if a==p and b==k]) for a,b in dict.fromkeys(t[:2] for t in tasks) if a!='triangle']
    rows=[]; log=[]
    for key,ids in groups:
        scores={k:sum(correct(p,i) for i in ids) for k,p in preds.items()}
        sh=[sum(correct(p,i) for i in ids) for p in ctrl]
        rand=mean([len(wins[i]) for i in ids])*len(ids)/len(ORDER)
        retry=[sum(any(a in wins[i] for a in order[:k]) for i in ids) for k in range(1,5)]
        unif=sum(1-__import__('math').prod((len(ORDER)-len(wins[i])-j)/(len(ORDER)-j) for j in range(4)) for i in ids)
        rows.append(dict(group=key,n=len(ids),**scores,shuffled_mean=mean(sh),shuffled_lo=min(sh),shuffled_hi=max(sh),
                       random_mean=round(rand,6),random4_mean=round(unif,6),
                       best_single_posthoc=max(sum(a in wins[i] for i in ids) for a in ORDER),
                       feasible=sum(bool(wins[i]) for i in ids),**{'retry'+str(i+1):c for i,c in enumerate(retry)}))
    for i,(p,f,t,m) in enumerate(tasks):
        a=preds['count'][i]
        log.append(dict(id=i,split=p,family=f,domain=m.bit_count(),target_hex=hex(t),domain_hex=hex(m),
                        accepted_hex=hex(success_mask(wins[i])),choice=a,solved=correct(preds['count'],i),
                        old=correct(preds['original'],i),flag_choice=preds['flag'][i],
                        learned_order_first_hit=next((j+1 for j,z in enumerate(order) if z in wins[i]),0),
                        witness=json.dumps(wins[i].get(a)),shuffled_hits=sum(correct(y,i) for y in ctrl)))
    write(out/'triangle.json',dict(patterns=raw,accepted=wins[-1],attempt_order=order,first=preds['count'][-1],
                                     formulas={a:H[v[1]][1] for a,v in wins[-1].items()}))
    table(out/'scores.csv',rows)
    table(out/'attempts.csv',log)
    print(out.name,'order',order[:12])
    for row in rows[:4]:print(row)
    print('diagnostics',len({tuple(int(x>0) for x in v) for v in cnt}))
    return models

def main(out):
    out.mkdir(parents=True,exist_ok=True)
    table(out/'probes.csv',[dict(index=i,program_id=q,expression=H[q][1]) for i,q in enumerate(PROBES)])
    for capped in [False,True]:trial(out/('capped' if capped else 'full'),capped)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=ROOT/'results')
    main(p.parse_args().out)
