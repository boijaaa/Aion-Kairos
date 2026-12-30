"""Exploratory follow-up. No human attendance data used."""
from study import *
import itertools
features=list(itertools.product((0,1),repeat=4))
def name(p):
    return ''.join(pair[x] for pair,x in zip(['直早','初常','未済','単同'],p))
def visit(i,p):
    e,r,c,g=p
    return '来' if [
        c and r, e or g, c+r+g>=2,
        r or (c and e), (g or c) and e, (e and r) or (g and c)
    ][i] else '欠'
hallnames='楓 桜 梅 椿 菫 椛 桃 橘 藤 葵 芹 萩'.split()
mapping=dict(zip(hallnames,ordered(list(itertools.product(range(6),[0,1])),7411)))
def base():
    return {'全会場共通':' '.join(map(name,ordered(features,116)))}
def pool(h,seen):
    return ordered([p for p in features if sum(p)%2==int(seen)],ord(h)+seen)
def later():
    frame={}
    for h,(i,f) in mapping.items():
        left=' '.join(name(p)+'='+visit(i,p) for p in pool(h,True)) if f else '未着'
        frame[h]=[left,' '.join(name(p) for p in pool(h,False))]
    return frame
def make_visit():
    for a in arms:
        dump(f'in/{a}10.json',base());dump(f'in/{a}11.json',later())
if __name__=='__main__':make_visit()

def evaluate_visit():
    records=[];summary=[];pattern=[]
    for a in 'PNL':
        prior=output(a,10)['全会場共通']; arrivals=output(a,11)
        assert len(prior)==16 and set(prior)==set('来欠') and set(arrivals)==set(hallnames)
        first=dict(zip(base()['全会場共通'].split(),prior,strict=True))
        for p in features:pattern.append(dict(arm=a,profile=name(p),pred=first[name(p)]))
        for h,(i,shown) in mapping.items():
            for j,(p,v) in enumerate(zip(pool(h,False),arrivals[h],strict=True),1):
                assert v in '来欠'
                b=first[name(p)];target=visit(i,p)
                records.append(dict(arm=a,hall=h,rule=i+1,seen=shown,place=j,profile=name(p),answer=target,prior=b,post=v,before=int(b==target),after=int(v==target),fix=int(b!=target and v==target),breakage=int(b==target and v!=target)))
        for shown in (0,1):
            for i in range(7):
                group=[r for r in records if r['arm']==a and r['seen']==shown and (i==0 or r['rule']==i)]
                summary.append(dict(arm=a,seen=shown,rule=i,n=len(group),**{k:sum(r[k] for r in group) for k in ('before','fix','breakage','after')}))
    table('prior.csv',pattern);table('visit_decisions.csv',records);table('visit_results.csv',summary)
    return summary,records
