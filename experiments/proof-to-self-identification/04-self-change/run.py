"""Reproduce the paired experiments. All learning precedes holdout evaluation."""
from pathlib import Path
import csv,json,sys,collections,statistics,math
from itertools import chain
from random import Random
import argparse
import benchmark as bm
from learner import train,freeze
from world import examples,environment,play,frame,dispatch,CHANNELS,HORIZON

ROOT=Path(__file__).resolve().parent
REPS=8
NTEST=512
NTRAIN=16000
TEMP=0.5
VARIANTS=['intact','last_only','no_symbol','no_previous_loss']
def save(path,obj):
    path.write_bytes((json.dumps(obj,indent=1,sort_keys=True,ensure_ascii=False)+'\n').encode())
def savecsv(path,rows):
    with path.open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
def require(c,msg):
    if not c: raise ValueError(msg)
def encode_model(p):
    return [list(k)+list(v) for k,v in sorted(p.items())]
def replay_model(rows):
    return {tuple(r[:-CHANNELS]):tuple(r[-CHANNELS:]) for r in rows}
def prepare(scores,rep):
    obs=list(examples(scores,91000+rep,NTRAIN))
    # The exact same randomly generated trajectories for all memory ablations.
    p={}
    for v in VARIANTS:
        p[v]=train(CHANNELS,((frame(*c,v),a,e) for c,a,e in obs))
    rng=Random(13100+rep)
    next_loss=[e for c,a,e in obs]
    rng.shuffle(next_loss)
    p['shuffle']=train(CHANNELS,((c,a,z) for (c,a,e),z in zip(obs,next_loss)))
    return p
def environments(rep):
    # 256 target words appear twice per block, with independent initial
    # preferences/routings. Evaluate only after training. No best-step pick.
    worlds=[]
    for i in range(NTEST):
        w=environment(75100000+rep*4096+i)
        worlds.append((w[0],w[1],i%256,w[3],w[4]))
    return worlds

def score_rows(p,scores,unequal,rep):
    worlds=environments(rep)
    primary=[play(p['intact'],scores,w) for w in worlds]
    for i,(w,r) in enumerate(zip(worlds,primary)):
        # For paired substitutions choose a different wiring and goal.
        donor=primary[(i+103)%NTEST]
        twin=play(p['intact'],scores,w,'outside')
        for k in ['actions','signals','loss','latches']:
            require(twin[k]==r[k],('twin',rep,i,k))
        require(r['inner']==(w[1]^twin['outer']) and twin['inner']==w[1],'hidden maps')
        require(r['transplant']==r['loss'][-1] and r['reset']==r['loss'][0],'transplant')
        require(twin['transplant']==r['loss'][0] and twin['reset']==r['loss'][-1],'twin transplant')
        require(r['changed']==2*((r['inner']^r['initial'])&255).bit_count(),'dispatch')
        tests={'inside':r,'outside':twin,
            'locked':play(p['intact'],scores,w,'locked'),
            'random':play({},scores,w),
            'shuffled_train':play(p['shuffle'],scores,w),
            'yoked_losses':play(p['intact'],scores,w,yoked=donor['loss']),
            'donor_actions':play({},scores,w,forced=donor['actions']),
            'fixed_dispatch':play(p['intact'],scores,w,'fixed_dispatch'),
            'resample':play(p['intact'],scores,w,'resample'),
            'ban_after_rise':play(p['intact'],scores,w,'ban_after_rise'),
            'heuristic':play({},scores,w,'heuristic'),
            'one_way':play(p['intact'],scores,w,'one_way'),
            'unequal':play(p['intact'],unequal,w),
            'unequal_random':play({},unequal,w)}
        for v in VARIANTS[1:]:tests[v]=play(p[v],scores,w,variant=v)
        yield i,tests

def summary(rows):
    m=statistics.mean
    metrics=['initial','final','transplant','reset','changed','perfect','improved','worse']
    result=[]
    for name in dict.fromkeys(r['mode'] for r in rows):
        sub=[r for r in rows if r['mode']==name]
        vals=[m(r['final'] for r in sub if r['rep']==j) for j in range(REPS)]
        result.append(dict(mode=name,n=len(sub),**{k:round(m(r[k] for r in sub),7) for k in metrics},
                           min_seed=round(min(vals),6),max_seed=round(max(vals),6)))
    return result

def collect(out,regenerate=True):
    out.mkdir(exist_ok=True,parents=True)
    (out/'models').mkdir(exist_ok=True)
    tasks=bm.make()
    scores,raw=bm.compile_losses(tasks)
    save(out/'tasks.json',tasks)
    save(out/'loss_table.json',raw)
    # The weighted version changes error increments but keeps 64 tests.
    weights=(2,2,3,3,5,5,6,6)
    unequal=[sum(weights[i] for i in range(8) if (a^b)>>i&1) for a in range(256) for b in range(256)]
    rows=[];detail=[];examples_out=[];curves=collections.defaultdict(collections.Counter)
    rates=collections.defaultdict(collections.Counter)
    for rep in range(REPS):
        f=out/'models'/f'{rep}.json'
        if regenerate:
            models=prepare(scores['train'],rep)
            save(f,{key:encode_model(model) for key,model in models.items()})
        p={v:freeze(replay_model(a),CHANNELS,TEMP) for v,a in json.loads(f.read_text()).items()}
        for i,tests in score_rows(p,scores['test'],unequal,rep):
            for name,r in tests.items():
                c=r['loss'];a=r['actions']
                rows.append(dict(rep=rep,case=i,mode=name,initial=c[0],final=c[-1],transplant=r['transplant'],
                        reset=r['reset'],changed=r['changed'],perfect=int(c[-1]==0),improved=int(c[-1]<c[0]),worse=int(c[-1]>c[0])))
                for t,cost in enumerate(c):curves[name][t]+=cost
                if name in ('inside','random','last_only','no_symbol','no_previous_loss','resample','fixed_dispatch','one_way','unequal'):
                    for t in range(1,len(a)):
                        label='rise' if c[t]>c[t-1] else ('fall' if c[t]<c[t-1] else 'same')
                        v=rates[name,label]
                        v['n']+=1;v['repeat']+=a[t]==a[t-1]
                        v['return']+=c[t+1]==c[t-1]
                        v['same_wire']+=r['signals'][t]==r['signals'][t-1]
                        v['self_hit']+=int(r['latches'][t-1]==a[t-1]//2)
                        v['self_hit_return']+=int(r['latches'][t-1]==a[t-1]//2 and c[t+1]==c[t-1])
            r=tests['inside']
            detail.append(dict(rep=rep,case=i,initial=r['initial'],target=r['target'],final=r['inner'],
                 actions=''.join(format(x,'x') for x in r['actions']),
                 signals=''.join(format(x,'x') for x in r['signals']),
                 effects=''.join(format(x,'x') for x in r['latches']),
                 costs=' '.join(map(str,r['loss']))))
            if rep==0 and i<3:examples_out.append({k:tests[k] for k in ['inside','outside','locked']})
        print('done',rep,flush=True)
    savecsv(out/'scores.csv',rows)
    savecsv(out/'traces.csv',detail)
    savecsv(out/'summary.csv',summary(rows))
    savecsv(out/'repeats.csv',[dict(mode=k[0],event=k[1],**v,repeat_rate=round(v['repeat']/v['n'],8),
             return_rate=round(v['return']/v['n'],8)) for k,v in rates.items()])
    savecsv(out/'curve.csv',[dict(step=t,**{name:round(v[t]/(NTEST*REPS),7) for name,v in curves.items()}) for t in range(HORIZON+1)])
    save(out/'example.json',examples_out)
    save(out/'design.json',dict(replicates=REPS,test_per_rep=NTEST,train_episodes=NTRAIN,
            horizon=HORIZON,temperature=TEMP,weights=weights))
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,default=ROOT/'results')
    ap.add_argument('--frozen',action='store_true')
    args=ap.parse_args()
    collect(args.out,not args.frozen)
