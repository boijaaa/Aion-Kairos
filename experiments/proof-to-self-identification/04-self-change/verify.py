"""Independent physical replay of every paired self/world trajectory.
No imports of the simulator, learner or the tools of either source repository.
"""
from pathlib import Path
from random import Random
import ast,csv,json
from collections import Counter
from statistics import mean
D=Path(__file__).resolve().parent/'results'
def read(n):
    with (D/n).open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))

def check(v):
    if not v:raise ValueError('mismatch')

def call(e,x):
    if isinstance(e,ast.Name):return (x>>int(e.id[1:]))&1
    u,v=call(e.left,x),call(e.right,x)
    if isinstance(e.op,ast.BitOr):return u|v
    check(isinstance(e.op,ast.BitAnd))
    return u&v

def costs(test):
    # Exhaustive evaluation of the two possible rules and all 32 probes.
    c=[]
    for block in test:
        values=[[0,0],[0,0]]
        for pair in block:
            funcs=[ast.parse(e,mode='eval').body for e in pair['rules']]
            def outputs(x):return tuple(call(f,x) for f in funcs)
            held=outputs(pair['held'])
            check(held[0]!=held[1])
            for truth in (0,1):
                for bank in (0,1):
                    rows=pair['good'] if truth==bank else pair['bad']
                    votes=[outputs(x) for x in rows]
                    probe=max(votes,key=lambda r:r[0]!=r[1])
                    for k in [0,1]:
                        pred=next(i for i,b in enumerate(probe) if b==probe[k])
                        values[bank][truth]+=int(held[pred]!=held[k])
        c.append(values)
    return c

def bits(n):
    return [(n>>i)&1 for i in range(16)]

def check_all():
    tasks=json.loads((D/'tasks.json').read_text())
    train=costs(tasks['train']);test=costs(tasks['test'])
    check(train==test)
    check({x for g in tasks['train'] for c in g for x in c['ids']}.isdisjoint(
          {x for g in tasks['test'] for c in g for x in c['ids']}))
    def score(ctrl,world):
        return sum(b[p][q] for b,p,q in zip(test,ctrl,world))
    metrics=Counter()
    raw=read('scores.csv')
    index={(int(r['rep']),int(r['case']),r['mode']):r for r in raw if r['mode'] in ('inside','outside','locked')}
    for row in read('traces.csv'):
        seed,i=int(row['rep']),int(row['case'])
        rnd=Random(75100000+seed*4096+i)
        perm=list(range(16));rnd.shuffle(perm)
        init=bits(rnd.randrange(65536))
        target=bits(i%256)
        z=init.copy()
        ctrl=init.copy()
        env=[0]*16
        loss=list(map(int,row['costs'].split()))
        check(score(z,target)==loss[0])
        before=loss[0]
        for t,(a,b,e) in enumerate(zip(row['actions'],row['signals'],row['effects'],strict=True)):
            a,b,e=int(a,16),int(b,16),int(e,16)
            # Physical position in the selected pair in each world.
            g=a//2
            inside=2*g+((a%2+z[g])%2)
            outside=2*g+((a%2+ctrl[g]+env[g])%2)
            check(inside==outside==b and perm[b]==e)
            z[e]=1-z[e];env[e]=1-env[e]
            ext=[(x+y)%2 for x,y in zip(target,env)]
            actual=score(z,target)
            check(actual==score(ctrl,ext)==loss[t+1])
            metrics['paired_steps']+=1
        check(len(loss)==49 and z==bits(int(row['final'])))
        # Completely fresh solver, empty memory, clean environment. Copy only
        # internal routing, then repeat with internal routing reset.
        a=index[seed,i,'inside'];b=index[seed,i,'outside']
        check(score(z,target)==int(a['transplant'])==int(b['reset'])==actual)
        check(score(ctrl,target)==int(b['transplant'])==int(a['reset'])==before)
        check(int(index[seed,i,'locked']['final'])==before)
        metrics['trials']+=1; metrics['improved']+=actual<before
        metrics['worse']+=actual>before;metrics['perfect']+=actual==0
        metrics['unchanged']+=actual==before
        metrics['initial']+=before;metrics['final']+=actual
    sums=read('summary.csv')
    for line in sums:
        sub=[r for r in raw if r['mode']==line['mode']]
        for col in ('initial','final','reset','transplant','improved','perfect','worse','changed'):
            check(abs(float(line[col])-mean(int(r[col]) for r in sub))<1e-6)
    print('PASS',dict(metrics))
if __name__=='__main__':check_all()
