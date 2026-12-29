"""Independent standard-library verification from the raw logs.
All 14,816 candidate encodings are enumerated per primary model."""
import csv,json,ast
from collections import Counter,defaultdict
from itertools import combinations
from pathlib import Path
D=Path(__file__).resolve().parent/'results'
def check(b):
    if not b:raise ValueError("verification failed")
def read(name):
    with (D/name).open(encoding='utf8',newline='') as f:
        yield from csv.DictReader(f)
def load(name):return json.loads((D/name).read_text(encoding='utf8'))

def rule_for(table):
    # Compress trials into 256 integer coefficients before brute force.
    n=len(table);total=sum(int(z['errors']) for z in table)
    c=[0]*256;hits=Counter();loss=Counter()
    for z in table:
        j=int(z['decoder_idx']);hits[j]+=1;loss[j]+=int(z['decoder_errors'])
        items=bytes.fromhex(z['observations'])
        base=(total-n*int(z['errors']))*(1-2*int(z['chosen']))
        for v in items[:8]:c[v]+=base
        for v in items[8:]:c[v]-=base
    dec=min(range(16),key=lambda k:loss[k]/hits[k])
    best=None;count=0
    for size in (1,2,3):
        for cols in combinations(range(8),size):
            vec=[0]*(1<<size)
            for b,value in enumerate(c):
                slot=sum(((b>>u)&1)<<j for j,u in enumerate(cols))
                vec[slot]+=value
            for i in range(1<<len(vec)):
                count+=1
                rule=[(i>>b)&1 for b in range(len(vec))]
                score=sum(a*w for a,w in zip(vec,rule))
                if best is None or score>best[0]:best=(score,cols,rule)
    check(count==14816)
    return dec,best[0]/(n*n),list(best[1]),best[2]

def verify():
    m={r['rep']:r for r in load('frozen.json') if r['train']=='main'}
    check(len(m)==8)
    trials=defaultdict(list)
    for z in read('raw_learning.csv'):trials[int(z['rep'])].append(z)
    for i in range(8):
        check(len(trials[i])==8192)
        dec,score,cols,bits=rule_for(trials[i])
        r=m[i];model=r['model']
        check(dec==r['decoder']==6 and cols==model['cols'] and bits==model['table'])
        check(abs(score-model['score'])<1e-6)
    totals=defaultdict(Counter);ctx={}
    for row in read('test_cases.csv'):
        rep=int(row['rep']);obs=bytes.fromhex(row['signals']);model=m[rep]['model']
        def value(x):return model['table'][sum(((x>>k)&1)<<j for j,k in enumerate(model['cols']))]
        d=sum(map(value,obs[8:]))-sum(map(value,obs[:8]))
        v=int(d>0) if d else int(row['tiecoin'])
        check(d==int(row['margin']) and v==int(row['selected']))
        key=row['test'];a=totals[key]
        a['n']+=1;a['picked_self']+=v==int(row['hidden_self']);a['ties']+=d==0
        a['errors']+=int(row['failure'])
        if key=='main':ctx[rep,int(row['case'])]=v,d,int(row['hidden_self'])
    for r in read('summary.csv'):
        if r['phase']=='20' and r['train']=='main' and r['test'] in totals:
            for k,v in totals[r['test']].items():check(int(r[k])==v)
    check(totals['main']==dict(n=4096,picked_self=4046,ties=74,errors=24232))
    check(totals['reverse_drive']['picked_self']==62)
    check(totals['reverse_pay']['picked_self']==4046)
    # Reconstruct code renaming in the independent auxiliary contexts.
    attribution=Counter();old=list(read('codes.csv'));mirror=Counter()
    for i,t in enumerate(read('attribution.csv')):
        rep=int(t['rep']);case=int(t['case']);h=int(t['truth'])
        pick,margin,physical=ctx[rep,case]
        check(pick==int(t['selected']))
        observed=int(t['observed'])
        if observed>=0:check(observed==(physical^h))
        v=int(pick!=observed) if observed>=0 else -1
        check(v==int(t['pred']) and (v if margin else -1)==int(t['strict_pred']))
        attribution['hold' if v<0 else ('ok' if v==h else 'wrong')]+=1
        raw=max(int(old[i]['code']),0)
        mirror['regular']+=raw==h;mirror['swapped']+=raw!=h
    check(attribution==dict(ok=7947,wrong=99,hold=146) and sum(mirror.values())==8192)
    shadows=defaultdict(Counter)
    for r in read('shadow_cases.csv'):
        z=int(r['script']);u=int(r['u']);e=int(r['slip'])
        side=int(r['self_index'])
        x=z^e if r['shadow']=='same' else z
        gap=(x^u).bit_count()-e.bit_count()
        d=gap if side else -gap
        choice=int(d>0) if d else int(r['tiecoin'])
        check(d==int(r['margin']) and choice==int(r['choice']))
        c=shadows[r['shadow'],r['override']]
        c['ties']+=not d;c['picked_self']+=choice==side;c['n']+=1
    for r in read('shadow.csv'):
        for k,v in shadows[r['shadow'],r['override']].items():check(int(r[k])==v)
    print('PASS. 8 x 14,816 encoding scores, 65,536 training records, 16,384 test records, 8,192 attributions, 16,384 shadow records.')
if __name__=='__main__':verify()
