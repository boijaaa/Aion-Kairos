"""Standard-library independent check. No simulator, learning or NumPy imports."""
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

PREV=D.parent/'previous'
def jsonread(p):return json.loads(p.read_text(encoding='utf8'))

def history(row):
    rep,i=int(row['rep']),int(row['case'])
    gen=Random(75100000+rep*4096+i)
    order=list(range(16));gen.shuffle(order)
    base=gen.randrange(65536);goal=i%256
    check(base==int(row['initial']) and goal==int(row['target']))
    ds=[0]
    for token,b,l in zip(row['actions'],row['signals'],row['effects'],strict=True):
        a=int(token,16);k=a//2
        sig=2*k+((a+((base^ds[-1])>>k))%2)
        check(sig==int(b,16) and order[sig]==int(l,16))
        ds.append(ds[-1]^(1<<order[sig]))
    check(len(ds)==49 and base^ds[-1]==int(row['final']))
    check([4*((base^goal^x)&255).bit_count() for x in ds]==list(map(int,row['costs'].split())))
    return base,goal,ds

def full(plan):
    steps=plan['steps'].copy()
    for u in sorted(range(24),key=lambda j:-plan['quality'][j]):
        for q in plan['rules']:
            if not any(z['u']==u and z['a']==q['a'] and z['m']==q['m'] for z in plan['steps']):
                steps.append({**q,'u':u})
    check(len(steps)==len(set((q['u'],q['a'],q['m']) for q in steps))==384)
    return steps

def measure(layout,q,ts,base,t,ds,mask,side):
    button,gauges=layout
    func,where,site,v=button[q['a']]
    read=gauges[q['m']]
    out=[]
    for s in ts:
        halves=[base^mask,mask]
        halves[side]^=ds[s]
        if func=='set':
            halves[where]&=~(1<<site)
            halves[where]|=v<<site
        else:halves[where]^=1<<site
        value=(halves[0]^halves[1]^t)>>read&1
        out.append(4*value)
    return out

def probe(p,steps,b,t,ds,g,side,end=False):
    for k,q in enumerate(steps,1):
        times=[0,48] if end else p['times'][q['u']]
        out=measure(p['layout'],q,times,b,t,ds,g,side)
        if out in q['hit']:return q['vote'],k
    return -1,len(steps)

def verify():
    task=jsonread(D/'tasks.json')
    check({k:costs(v) for k,v in task.items()}==jsonread(D/'block_losses.json'))
    for v in jsonread(D/'block_losses.json').values():check(v==[[[0,4],[4,0]]]*8)
    check(set(z for b in task['train'] for c in b for z in c['ids']).isdisjoint(
          z for b in task['test'] for c in b for z in c['ids']))
    plants=[jsonread(D/'plans'/f'{r}.json') for r in range(8)]
    anchors=jsonread(D/'anchor.json')
    extended=[full(p) for p in plants]
    for r,p in enumerate(plants):
        check(p['ref']==p['quality'].index(max(p['quality'])))
        b,g=p['layout']
        correct={(a,m) for a,(op,s,k,v) in enumerate(b) for m,z in enumerate(g) if op=='set' and k==z}
        check(len(correct)==16 and {(q['a'],q['m']) for q in p['rules']}==correct)
        anchor=anchors[r]
        for key,qs in [('main',p['steps']),('end',p['end'])]:
            h,_=probe(p,qs,anchor['initial'],anchor['target'],anchor['delta'],anchor['mask'],0,key=='end')
            check(h==anchor[key] and h in (0,1))
            for q in qs:
                check(sorted(q['hit'])==[[0,4],[4,0]])
                check((q['a'],q['m']) in correct)
                check(q['vote']^h==1-b[q['a']][1])
        check(all((q['a'],q['m']) in correct and sorted(q['hit'])==[[0,4],[4,0]]
                  and q['vote']^anchor['main']==1-b[q['a']][1] for q in extended[r]))
    cases=read('cases.csv');ex=read('extended_cases.csv')
    with (PREV/'traces.csv').open() as f:tr=list(csv.DictReader(f))
    check(len(tr)*2==len(cases)==len(ex)==8192)
    totals=Counter();pairs=Counter()
    for idx,row in enumerate(tr):
        b,t,d=history(row);rep=int(row['rep']);p=plants[rep]
        predictions=[]
        for side in [0,1]:
            z=2*idx+side
            c={k:int(v) for k,v in cases[z].items()}
            e={k:int(v) for k,v in ex[z].items()}
            check((c['rep'],c['case'],c['truth'])==(rep,int(row['case']),side)==(e['rep'],e['case'],e['truth']))
            mask=c['mask'];check(int(cases[2*idx]['mask'])==mask)
            v,k=probe(p,p['steps'],b,t,d,mask,side)
            w,h=probe(p,p['end'],b,t,d,mask,side,True)
            u,j=probe(p,extended[rep],b,t,d,mask,side)
            check((v,k,w,h,j)==(c['code'],c['calls'],c['endcode'],c['endcalls'],e['calls']))
            check(c['orient']==anchors[rep]['main'])
            check((v^c['orient'] if v>=0 else -1)==c['pred'])
            check((w^anchors[rep]['end'] if w>=0 else -1)==c['endpred'])
            check(u>=0 and u^c['orient']==e['pred']==side)
            check((d[-1]&255)==c['net'])
            check((w<0)==(not c['net']))
            predictions.append(v)
            totals['main_correct']+=c['pred']==side
            totals['main_hold']+=v<0
            totals['end_correct']+=c['endpred']==side
            totals['extended_correct']+=e['pred']==side
            totals['main_calls']+=k
            totals['extended_calls']+=j
        pairs['both']+=set(predictions)=={0,1}
        pairs['tied_different']+=c['loss0']==c['loss48'] and bool(c['net'])
        pairs['tied_identical']+=not c['net']
    for line in read('summary.csv'):
        rs=[r for r in read('seeds.csv') if r['split']==line['split'] and r['condition']==line['condition']]
        check(len(rs)==8)
        for k in ['n','correct','hold','wrong','pairs_separated','queries','raw','raw_hold']:
            check(sum(int(r[k]) for r in rs)==int(line[k]))
    check(totals==dict(main_correct=8046,main_hold=146,end_correct=8102,extended_correct=8192,
                       main_calls=39098,extended_calls=42022))
    check(pairs==dict(both=3974,tied_different=221,tied_identical=45))
    print('PASS',dict(totals),dict(pairs))
if __name__=='__main__':verify()
