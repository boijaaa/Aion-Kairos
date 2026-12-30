"""A separate noiseless identification task. It does not simulate conversation."""
from itertools import combinations, product
from collections import defaultdict
from score import out

def rules(th):
    yield from (('X',t,None) for t in th)
    yield from (('Y',None,t) for t in th)
    yield from product(('OR','AND'),th,th)
def judge(r,p):
    f,a,b=r;x,y=p
    if f=='X':return x>=a
    if f=='Y':return y>=b
    if f=='OR':return x>=a or y>=b
    return x>=a and y>=b

def grid():
    summary=[];records=[]
    for lo,hi in [(5,5),(3,7),(1,10)]:
        rs=list(rules(range(lo,hi+1)))
        universe=list(product(range(11),repeat=2))
        truth=[tuple(judge(r,p) for p in universe) for r in rs]
        assert len(set(truth))==len(rs)
        for band,low,high in [('moderate',(3,4),(6,7)),('extreme',(0,1),(9,10))]:
            for mode in ['same','cross']:
                pool=list(product(low,low if mode=='same' else high))+list(product(high,high if mode=='same' else low))
                # Exhaust every unordered pick of four observations without replacement.
                per=[]
                for test in combinations(pool,4):
                    buckets=defaultdict(list)
                    for k,r in enumerate(rs):buckets[tuple(judge(r,p) for p in test)].append(k)
                    family=unique=sum_sq=hits=0
                    unused=[j for j,p in enumerate(universe) if p not in test]
                    for members in buckets.values():
                        n=len(members)
                        family+=n*int(len({rs[k][0] for k in members})==1)
                        unique+=int(n==1)
                        sum_sq+=n*n
                        for j in unused:
                            ones=sum(truth[k][j] for k in members)
                            hits+=max(ones,n-ones)
                    row=dict(lo=lo,hi=hi,band=band,mode=mode,query=str(test),rules=len(rs),family=family,unique=unique,sum_remaining=sum_sq,unseen_hits=hits)
                    per.append(row);records.append(row)
                assert len(per)==70
                n=len(per)*len(rs)
                sm=lambda f:sum(r[f] for r in per)
                summary.append(dict(lo=lo,hi=hi,band=band,mode=mode,sets=len(per),rules=len(rs),cases=n,family_count=sm('family'),unique_count=sm('unique'),family_rate=sm('family')/n,unique_rate=sm('unique')/n,mean_remaining=sm('sum_remaining')/n,prediction=sm('unseen_hits')/(n*117)))
    out('grid_detail.csv',records);out('grid_summary.csv',summary)
    return summary
if __name__=='__main__':
    for r in grid():print(r)
