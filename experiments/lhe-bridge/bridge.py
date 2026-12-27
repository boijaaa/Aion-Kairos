"""Ablate only project R12; no other project loses a feature."""
if not __debug__: raise SystemExit('Checks require assertions.')
import csv, itertools
from fractions import Fraction as F
from pathlib import Path
from collections import Counter
BASE=Path(__file__).resolve().parent
def read(f):
    with (BASE/f).open(encoding='utf8',newline='') as src:return list(csv.DictReader(src))
def save(f,rs):
    with (BASE/f).open('w',encoding='utf8',newline='') as dst:
        w=csv.DictWriter(dst,fieldnames=list(rs[0]),lineterminator='\n')
        w.writeheader();w.writerows(rs)
def fmt(s):return ' '.join(map(str,sorted(s)))
N=tuple(range(16))
orders={'original':N,'first_commit':(0,1,2,4,5,6,3,*range(7,16))}
X=[{int(r['id']) for r in read('features.csv') if r['id']!='06' and str(i) in r['repos'].split()} for i in N]
T=(1,4,8,16)
assert X[12]==set(T)
modules=('M01','M02','M03','M04','M05','M06')
providers=({1,8},{8},{1,8},{1,8},{4,16},{4})
def union(idx,defs=providers):return set().union(*(defs[i] for i in idx))
def jac(a,b):return F(len(a^b),len(a|b)) if a or b else F(0)
def distances(y,kind='jaccard'):
    z=[jac(i,y[15]) for i in y]
    def d(i,j):
        if kind=='scalar':return abs(z[i]-z[j])
        if kind=='hamming':return F(len(y[i]^y[j]),15)
        if kind=='shared2':return int(len(y[i]&y[j])<2)
        return jac(y[i],y[j])
    return [[d(i,j) for j in N] for i in N]
def tags(mask):return {v for i,v in enumerate(T) if mask>>i&1}
def maskof(x):return sum(1<<i for i,v in enumerate(T) if v in x)
def replay(seq,d,t,omit=()):
    path=[0]
    for j in seq[1:]:
        if j not in omit and d[path[-1]][j]<=t:path.append(j)
    return path
def dp(d,t,skip=()):
    allowed=[[v<=t for v in row] for row in d]
    count=Counter({0:1})
    for j in range(1,15):
        if j in skip:continue
        nxt=count.copy()
        for i,n in count.items():nxt[j if allowed[i][j] else i]+=n
        count=nxt
    pos={0}
    for _ in N:
        pos=pos|{j for j in N if j not in skip and any(allowed[i][j] for i in pos)}
    return sum(n for i,n in count.items() if allowed[i][15]),int(15 in pos)
def main():
    primary=[];sweep=[];details=[]
    for mask in range(16):
        y=X.copy()
        y[12]=tags(mask)
        for metric in ('jaccard','scalar','hamming','shared2'):
            D=distances(y,metric)
            grid=sorted({F(0),F(1),*(D[i][j] for i,j in itertools.combinations(N,2))})
            if metric=='shared2':grid=[F(0)]
            for name,seq in orders.items():
                first=None
                for k,t in enumerate(grid):
                    path=replay(seq,D,t)
                    if path[-1]==15 and first is None:first=t
                    u=grid[min(k+1,len(grid)-1)]
                    assert replay(seq,D,(t+u)/2)==path
                    sweep.append(dict(mask=mask,order=name,metric=metric,lower=t,upper=u,reached=int(path[-1]==15),path=fmt(path) if name=='original' else ' '.join(map(str,path))))
                if metric!='jaccard':continue
                for t in [F(5,7),F(3,4),F(4,5),F(5,6),F(7,8),F(8,9),F(9,10)]:
                    path=replay(seq,D,t)
                    rec=dict(mask=mask,order=name,threshold=t,retained=fmt(y[12]),removed=fmt(set(T)-y[12]),
                        sim08=1-D[8][12],sim14=1-D[12][14],sim15=1-D[12][15],
                        min_success=first,path=' '.join(map(str,path)),last=path[-1],reached=int(path[-1]==15))
                    if t==F(3,4) and name=='original':
                        n,g=dp(D,t)
                        primary.append(dict(**rec,subset_successes=n,any_order=g))
                    details.append(rec)
    for row in primary:
        y=X.copy()
        y[12]=tags(row['mask'])
        row['shared2_successes']=dp(distances(y,'shared2'),0)[0]
    save('features_16.csv',primary);save('thresholds.csv',sweep);save('selected_thresholds.csv',details)
    save('mapping.csv',[dict(module=m,feature_ids=fmt(p)) for m,p in zip(modules,providers)])
    variants=[]
    for row in read('module_replay.csv'):
        b=int(row['mask']);idx=[i for i in range(6) if b>>i&1]
        assert [modules[i] for i in idx]==row['kept'].split()
        for condition in ['fixed_weights','no_inherited_ranking','strict_sources']:
            defs=list(providers)
            if condition=='no_inherited_ranking' and 4 not in idx:defs[5]=set()
            if condition=='strict_sources':defs[0]={1}
            x=union(idx,defs);a=primary[maskof(x)]
            variants.append(dict(condition=condition,mask=b,kept=row['kept'],removed=row['removed'],tags=fmt(x),target=a['reached'],last=a['last'],subsets=a['subset_successes']))
    save('modules_64.csv',variants)
    print('Successes by tag choice', [(a['retained'],a['subset_successes']) for a in primary if a['reached']])
    for c in ('fixed_weights','no_inherited_ranking','strict_sources'):
        rr=[a for a in variants if a['condition']==c and a['target']]
        print(c,len(rr),[a['kept'] for a in rr if len(a['kept'].split())==2])
if __name__=='__main__':main()
