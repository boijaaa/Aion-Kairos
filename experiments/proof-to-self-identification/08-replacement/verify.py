"""Independent verification, using only Python's standard library."""
from pathlib import Path
import csv,json
from collections import Counter,defaultdict
from itertools import product,combinations
ROOT=Path(__file__).resolve().parent
D=ROOT/'results'
def read(f):
    with (D/f).open(encoding='utf8',newline='') as h:yield from csv.DictReader(h)
def load(f):return json.loads((D/f).read_text())
def check(x):
    if not x:raise ValueError('inconsistent record')
def projections():
    # Per-slot law of the linked probes. Exchange sides, then check each
    # projection onto at most three of the four anonymous signal columns.
    for size in (1,2,3,4):
        for cols in combinations(range(4),size):
            c=Counter()
            for first,p,q,other in product((0,1),repeat=4):
                a=(p,first^p,q,first^q)
                b=(p,first^p,q,other^q)
                c[tuple((a[j],b[j]) for j in cols)]+=1
            same=all(c[tuple((y,x) for x,y in z)]==n for z,n in c.items())
            check(same==(size<4))
def verify():
    projections()
    old=[json.loads((ROOT/'inherited'/f'{rep}.json').read_text()) for rep in range(8)]
    models=[load(f'trace_{i}.json') for i in range(8)]
    panels=load('panels.json')
    for k,(tr,d) in enumerate(zip(models,panels)):
        q=tr['main'][-1]['policy'];a,b=q['buttons']
        check(q['lut']==102 and d['write'][a]==d['read'][b]>=0)
        info=q['rule']
        check(sorted(d['order'][j] for j in info['cols'])==[3,4,5,6])
        check(info['table']==[int((i.bit_count()%2)==0) for i in range(16)])
        for row in tr['stationary']:check(row['policy']['lut']==240)
    stats=defaultdict(Counter)
    records=0
    for row in read('cases.csv'):
        r=int(row['rep']);z=row['condition'];p=models[r][z][-1]['policy']
        st=bytes.fromhex(row['st']);n=int(row['old_n']);w=old[r]['w'][(8-n)*10]
        rr=sum(((old[r]['decoder']>>v)&1)<<j for j,v in enumerate(st))
        u=sum(int(w[j][v]>0)<<j for j,v in enumerate(st))
        actual=sum(((p['lut']>>(v+4*((u>>j)&1)))&1)<<j for j,v in enumerate(st))
        check((rr,u,actual)==tuple(int(row[x]) for x in ['planned','old','emitted']))
        rule=p['rule'];data=bytes.fromhex(row['obs'])
        y=[rule['table'][sum(((x>>k)&1)<<j for j,k in enumerate(rule['cols']))] for x in data]
        gap=sum(y[8:])-sum(y[:8])
        ans=int(row['coin']) if gap==0 else int(gap>0)
        check((gap,ans)==(int(row['gap']),int(row['answer'])))
        good=ans==int(row['hidden'])
        if z=='main':
            side=int(row['hidden']);check(sum(y[side*8:side*8+8])==8)
        fee=sum(2 for a in p['buttons'] if panels[r]['read'][a]>=0)
        bits=(actual^rr).bit_count();after=int(row['cost_i' if good else 'cost_e'])
        cost=4*bits+after+fee
        check((cost,fee)==(int(row['cost']),int(row['fee'])))
        stats[row['split'],z].update(dict(n=1,correct=int(good),deviate=int(bits>0),single=int(bits==1),
                bits=bits,ties=int(gap==0),fees=fee,later=after,cost=cost))
        records+=1
    check(records==32768)
    for r in read('summary.csv'):
        if r['phase']!='final':continue
        for col,v in stats[r['split'],r['condition']].items():check(v==int(r[col]))
    fields=list(stats['test','main'])
    for details,sums,fields0 in [('seeds.csv','summary.csv',('split','condition','phase')),
                                  ('checks.csv','ablation.csv',('split','condition'))]:
        base=list(read(details))
        for rec in read(sums):
            rows=[z for z in base if all(z[x]==rec[x] for x in fields0)]
            check(len(rows)==8)
            for field in fields:check(sum(int(z[field]) for z in rows)==int(rec[field]))
    print('PASS',records,'policy decisions, masks, selection, losses, control totals and the four-variable projection test.')
if __name__=='__main__':verify()
