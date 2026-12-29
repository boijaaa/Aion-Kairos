"""Intersection of all optimal flip sets via an independent bit-level DP, and literal locks."""
from math import comb
from itertools import combinations
import csv
from pathlib import Path
from minimum import opt, count


def chain(p,q,u):
    return ('0'*(p+q+u),'1'*p+'0'*(q+u),'1'*(p+q)+'0'*u)


def save(path,rows):
    with path.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def intersection(rows):
    """DP key = actual AB, BC, CA distances. Value = min cost, ways, AND of flip masks."""
    states={(0,0,0):(0,1,0)}
    for j,chars in enumerate(zip(*rows)):
        x=int(''.join(chars),2)
        nxt={}
        opts=[]
        for y in range(8):
            a,b,c=y>>2,(y>>1)&1,y&1
            opts.append((a^b,b^c,c^a,(x^y).bit_count(),(x^y)<<(3*j)))
        for (ab,bc,ca),(d,w,m) in states.items():
            for dab,dbc,dca,cost,mask in opts:
                point=(ab+dab,bc+dbc,ca+dca)
                old=nxt.get(point)
                step=d+cost
                if old is None or step<old[0]:
                    nxt[point]=(step,w,m|mask)
                elif step==old[0]:
                    nxt[point]=(step,w+old[1],old[2]&(m|mask))
        states=nxt
    valid=[v for (a,b,c),v in states.items() if a==b==c>0]
    best=min(v[0] for v in valid)
    ways=0
    common=-1
    for cost,w,m in valid:
        if cost==best:
            ways+=w
            common &= m
    cells=['ABC'[i]+str(j+1) for j in range(len(rows[0])) for i in range(3)
           if common & (1<<(3*j+2-i))]
    return best,ways,cells


def literal(rows,locked):
    """Try every allowed subset until a whole successful layer has been counted."""
    n=len(rows[0])
    cells=[(i,1<<(n-j-1)) for i in range(3) for j in range(n) if 'ABC'[i]+str(j+1) not in locked]
    words=[int(x,2) for x in rows]
    checked=0
    for d in range(len(cells)+1):
        hits=0
        for choice in combinations(cells,d):
            vals=words.copy()
            for i,m in choice:
                vals[i]^=m
            a,b,c=vals
            hits+=((a^b).bit_count()==(b^c).bit_count()==(c^a).bit_count()>0)
            checked+=1
        if hits:
            return d,hits,checked
    return None,0,checked


def check(out):
    data=[]
    tests=[]
    for n in range(3,17):
        for p in range(1,n):
            for q in range(1,n-p+1):
                u=n-p-q
                h=(u,p,0,q)
                d,ks=opt(h)
                best,ways,forced=intersection(chain(p,q,u))
                assert d==best and ways==sum(count(h,k) for k in ks)
                t,r=divmod(p+q,3)
                expected=u==1 and r==2 and min(p,q)>=t+1
                assert forced==(['B'+str(n)] if expected else [])
                if expected:
                    assert ways==comb(p,t+1)*comb(q,t+1)
                data.append(dict(width=n,p=p,q=q,u=u,weight=comb(n,p)*comb(n-p,q)*2**u,
                                 minimum=d,ways=ways,mandatory=' '.join(forced)))
    for u in range(3):
        n=8+u
        rows=chain(4,4,u)
        d,w,forced=intersection(rows)
        controls=[[]]+[[r+str(i)] for r in 'ABC' for i in range(1,n+1)]
        if u==2:
            controls.append(['B9','B10'])
        for locked in controls:
            k,ways,checks=literal(rows,locked)
            if not locked:
                assert (d,w)==(k,ways)
            if len(locked)==1:
                assert k==d+int(locked[0] in forced)
            if len(locked)==2:
                assert k==4
            tests.append(dict(width=n,locked=' '.join(locked),minimum=k,ways=ways,subsets=checks))
    save(out/'mandatory.csv',data)
    save(out/'locks.csv',tests)
    return dict(classes=len(data),classes_with_mandatory=sum(bool(row['mandatory']) for row in data),
                labeled_chains=sum(row['weight'] for row in data),
                labeled_chains_with_mandatory=sum(row['weight'] for row in data if row['mandatory']),
                cases=len(tests),subsets=sum(r['subsets'] for r in tests),max_mandatory=max(len(r['mandatory'].split()) for r in data))


if __name__=='__main__':
    out=Path('results')
    out.mkdir(exist_ok=True)
    print(check(out))
