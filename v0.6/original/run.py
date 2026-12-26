"""Python 3.10+. Deterministic finite pilot, no dependencies."""
from itertools import combinations,product
from collections import Counter,defaultdict
import csv
def gates(j,x,k):
    a,b=list(combinations(range(4),2))[j//80]
    c,d=list(combinations(range(5),2))[j//8%10]
    def op(u,v,m): return (u|v) if j&m else (u&v)
    p=op(x[a],x[b],4)^(k==1)
    z=x+(p,)
    q=op(z[c],z[d],2)^(k==2)
    return op(p,q,1)
def row(j):
    y,a,b=zip(*[[gates(j,x,k) for k in range(3)] for x in product(range(2),repeat=4)])
    f=tuple(i^u for i,u in zip(y,a))
    g=tuple(i^u for i,u in zip(y,b))
    return y+tuple(i|u for i,u in zip(f,g))+f+g
R=list(map(row,range(480)))
assert [len(set(r[a:b] for r in R)) for a,b in [(0,16),(16,32),(0,32)]]==[68,109,264]
assert len(set(r[:16]+r[32:] for r in R))==408
# Learn peer sensor from public examples on OTHER wiring families.
def calibrate(j,agent,n):
    pool=[k for k in range(4) if k!=agent]
    for t in range(n):
        h=8*(((j//96+1)%5)*12+t)+(3*t+2)%8
        x=(5*t+3)%16
        assert h//8!=j//8
        pool=[k for k in pool if R[h][16*k+x]==R[h][16*(1-agent)+x]]
    return pool
with open('transfer.csv','w',newline='') as out:
    w=csv.writer(out);w.writerow(['id','agent','demos','hypotheses','unique','expected_correct_of16'])
    for n in [0,3,6,12]:
        for a in [0,1]:
            vals=[]
            for j,r in enumerate(R):
                p=calibrate(j,a,n)
                score=sum(r[16*k+x]==r[16*(1-a)+x] for k in p for x in range(16))/len(p)
                vals.append((len(p)==1,score))
                w.writerow([j,a,n,str(p),*vals[-1]])
            print(n,a,sum(v[0] for v in vals),round(sum(v[1] for v in vals)/7680,4))
ALL=tuple(range(480))
VARIABLE={q for q in range(32) if len(set(r[q] for r in R))>1}
def split(s,q,v):return tuple(h for h in s if R[h][q]==v)
def play(j,mode,reopen,reverse=True):
    s=ALL; history=[]; used=set(); snapshots=[]; moves=[]; cross=[0,0,0]
    seq='010101'+('101010' if reverse else '010101')+'0101'
    for t,ch in enumerate(seq):
        a=int(ch);stage=int(t>=6)+int(t>=12)
        if t==reopen:
            s=tuple(h for h in ALL if all(R[h][q]==v for q,v in history))
        allowed=[a]
        if mode=='swap' and stage==1:allowed=[1-a]
        if mode=='free' or (mode=='learn' and len(calibrate(j,a,6))==1):allowed+=[1-a]
        def utility(q):
            count=sum(R[h][q] for h in s)
            return min(count,len(s)-count),int(q//16==a),-q
        options=[16*b+x for b in allowed for x in range(16) if 16*b+x not in used]
        q=max(options,key=utility)
        cross[stage]+=int(q//16!=a)
        used.add(q);v=R[j][q];history.append((q,v));moves.append(str(q))
        nxt=split(s,q,v)
        # If all retained models fail, re-evaluate every model against the trace.
        s=nxt or tuple(h for h in ALL if all(R[h][u]==y for u,y in history))
        if t in (5,11,15):
            pred=[int(sum(R[h][u] for h in s)*2>len(s)) for u in range(32)]
            snapshots.append(sum(x==y for x,y in zip(pred,R[j][:32])))
            if t==5 and reopen!=-2:
                # compress to one representative, nearest to majority
                s=(min(s,key=lambda h:sum(x!=y for x,y in zip(pred,R[h]))),)
    full=tuple(h for h in ALL if all(R[h][q]==v for q,v in history))
    assert j in full
    inferred=sum(q not in used and q in VARIABLE and all(R[h][q]==R[j][q] for h in full) for q in range(32))
    return [*snapshots,*cross,inferred,len(full),int(j in s),','.join(moves)]
with open('episodes.csv','w',newline='') as out:
    w=csv.writer(out);w.writerow('id mode reopen reverse first second final cross1 cross2 cross3 inferred consistent retained queries'.split())
    for m,k,rev in product(['own','swap','learn','free'],[-2,-1,6,10,12],[True,False]):
        vals=[]
        for j in ALL:
            rowdata=play(j,m,k,rev)
            vals.append(rowdata);w.writerow([j,m,k,rev,*rowdata])
        if rev and (m=='learn' or k==-2):
            print(m,k,[round(sum(c)/480,3) for c in list(zip(*vals))[:-1]])
