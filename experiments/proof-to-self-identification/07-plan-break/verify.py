"""Independent standard-library check of every held-out decision and cost."""
from pathlib import Path
import csv,json
from collections import Counter,defaultdict
D=Path(__file__).resolve().parent/'results'
def read(n):
    with (D/n).open(encoding='utf8',newline='') as f:yield from csv.DictReader(f)
def check(b):
    if not b:raise ValueError('check failed')
def load(j):
    return json.loads((D/j).read_text())
def predict(w,lo,hi,a,b):
    ans=0
    for j in range(8):
        k=(lo>>j)%2+2*((hi>>j)%2)
        if w[9*a+b][j][k]>0:ans+=1<<j
    return ans
def verify():
    weights=[{x['config']:x['w'] for x in load(f'policy_{j}.json')} for j in range(8)]
    rules=json.loads((D.parent/'prior'/'frozen.json').read_text())
    check([x['decoder'] for x in rules if x['train']=='main']==[6]*8)
    check(all(z==[[[0,4],[4,0]]]*8 for z in load('block.json').values()))
    obj=defaultdict(Counter);masks=defaultdict(Counter);history={}
    for v in read('trials.csv'):
        split=v.pop('split')
        x={k:int(w) for k,w in v.items()}
        rep=x['rep'];seen=x['prior'];k=x['case']
        key=split,rep,k
        base=(x['first'],x['second'],x['noise'],x['self'],x['tiecoin'],x['future_i'],x['future_e'])
        if seen:check(history[key]==base)
        else:history[key]=base
        i=x['self'];a=x['score0'];b=x['score1'];r=x['plan']
        check((a==b) if not seen else a+b==8)
        check(r==x['first']^x['second'])
        for ch,name in [('learned','main'),('trained_live','live'),('trained_blind','blind'),('small_update','small'),('shuffled_loss','shuffle')]:
            check(x[ch]==predict(weights[rep][name],x['first'],x['second'],a,b))
        check(x['learned']==x['live_zero_shot']==x['post_blocked'])
        for name in ('learned','plan','random_timing','always_one','post_blocked','live_zero_shot',
                     'trained_live','trained_blind','small_update','shuffled_loss'):
            u=x[name]
            if name in ('learned','random_timing'):masks[split,rep,name][r^u]+=1
            actual=u^x['noise'];mirror=(u if name in ('live_zero_shot','trained_live') else r)^x['noise']
            signals=(actual,mirror) if not i else (mirror,actual)
            scores=[a,b]
            if name not in ('post_blocked','trained_blind'):
                for s in [0,1]:
                    scores[s]+=sum(((u>>j)%2)==((signals[s]>>j)%2) for j in range(8))
            pick=x['tiecoin'] if scores[0]==scores[1] else int(scores[1]>scores[0])
            cost=x['future_i'] if pick==i else x['future_e']
            d=(u^r).bit_count()
            obj[split,seen,name].update(dict(n=1,changed=int(d>0),single=int(d==1),bits=d,good=int(i==pick),
                 ties=int(scores[0]==scores[1]),now=4*d,after=cost,total=4*d+cost))
    for split in ('test','fresh'):
        for rep in range(8):check(masks[split,rep,'learned']==masks[split,rep,'random_timing'])
    check(len(history)==8192 and len(obj)==40)
    for r in read('summary.csv'):
        c=obj[r['split'],int(r['prior']),r['method']]
        for j,v in c.items():check(v==int(r[j]))
    for r in read('joint.csv'):
        for col in ('good','n','bits','total','changed','single','ties','now','after'):
            check(sum(obj[r['split'],k,r['method']][col] for k in (0,1))==int(r[col]))
    seq=list(read('switch_seeds.csv'))
    for p in read('switch.csv'):
        sub=[r for r in seq if r['phase']==p['phase'] and r['batch']==p['batch']]
        check(len(sub)==8)
        for col in ['n','changed','good','total']:check(sum(int(x[col]) for x in sub)==int(p[col]))
    print('PASS 16,384 trials, 163,840 scores, paired histories, all masks and switch summaries.')
if __name__=='__main__':verify()
