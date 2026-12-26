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
from functools import lru_cache
from math import comb
ALL=(1<<480)-1
Q=range(32)
M=[sum(r[q]<<j for j,r in enumerate(R)) for q in Q]
def members(s):
    while s:
        b=s&-s;yield b.bit_length()-1;s-=b
def keep(s,q,v):return s&(M[q] if v else ~M[q])
def balance(s,q):
    n=(s&M[q]).bit_count();return min(n,s.bit_count()-n)
@lru_cache(None)
def pred(s):return tuple(int((s&m).bit_count()*2>s.bit_count()) for m in M)
def errors(j,s):return [q for q in Q if pred(s)[q]!=R[j][q]]
def rep(s):return min(members(s),key=lambda h:len(errors(h,s)))
def choose(s,a,cap,used):
    return max((q for q in Q if q not in used and (cap[a] or q//16==a)),key=lambda q:(balance(s,q),q//16==a,-q))
def ans(j,q):return R[j][q]
def caps(j,m):return tuple(m=='learn' and len(calibrate(j,a,6))==1 for a in (0,1))
def start(j,c):
    s=ALL;qs=[]
    for a in [0,1]*3:
        q=choose(s,a,c,qs);qs.append(q);s=keep(s,q,ans(j,q))
    return rep(s),qs,s
import gzip
from pathlib import Path
source = Path('original/episodes.csv')
if not source.exists():
    source.write_bytes(gzip.decompress(Path('original/episodes.csv.gz').read_bytes()))
old={(int(r['id']),int(r['reopen'])):r for r in csv.DictReader(open('original/episodes.csv')) if r['mode']=='learn' and r['reverse']=='True'}
base=[int(old[j,-1]['final']) for j in range(480)]
assert sum(base)==15006
def write(name,cols,data):
    with open(name+'.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(cols.split());w.writerows(data)
loss=[];trace=[]
for (j,t),rowdata in old.items():
    if t not in (10,12) or int(rowdata['final'])>=base[j]:continue
    for k in (-1,t):
        s=full=ALL;used=[];c=caps(j,'learn')
        for i,q in enumerate(map(int,old[j,k]['queries'].split(','))):
            if i==k:s=full
            a=int('0101011010100101'[i])
            assert q==choose(s,a,c,used)
            used.append(q);v=ans(j,q);full=keep(full,q,v)
            s=keep(s,q,v) or full
            if i==5:s=1<<rep(s)
            trace.append([j,t,k,i+1,q,v,list(members(s)),list(members(full)),errors(j,s)])
        assert 32-len(errors(j,s))==int(old[j,k]['final'])
        if k==t:
            loss.append([j,k,base[j],32-len(errors(j,s)),list(members(s)),errors(j,s),[(q,(M[q]&s).bit_count(),s.bit_count(),ans(j,q)) for q in errors(j,s)]])
assert len(loss)==5
print(loss)
write('loss','id reopen before after candidates wrong vote_counts',loss)
write('trace','id pair reopen step q value retained all_consistent wrong',trace)
# Only r and selected question IDs cross the boundary. No original answers, used mask or candidates.
def encode(r,qs,k,kind):
    if kind=='balanced':qs=sorted(qs,key=lambda q:(-balance(ALL,q),q))
    return r,tuple(qs[:k])
def decode(packet):
    r,hints=packet;s=ALL
    for q in hints:s=keep(s,q,R[r][q])
    return s
def resume(packet,c,reverse,cut,oracle):
    s=decode(packet);used=set(packet[1]);path=[];miss=0
    for i,a in enumerate(([1,0] if reverse else [0,1])*3+[0,1]*2):
        q=choose(s,a,c,used);used.add(q);path.append(q)
        nxt=keep(s,q,oracle(q))
        if nxt:s=nxt
        else:miss+=1 # impossible after irreversible lock, no recovery
        if cut and i==0:s=1<<rep(s)
    return s,path,miss
def sign(d):
    w=sum(x>0 for x in d);l=sum(x<0 for x in d);n=w+l
    return min(1,2*sum(comb(n,x) for x in range(min(w,l)+1))/2**n)
def compare(scores,ref):
    d=[a-b for a,b in zip(scores,ref)]
    return [100*sum(scores)/15360,scores.count(32),sum(x>0 for x in d),d.count(0),sum(x<0 for x in d),sign(d),sign([sum(d[i:i+8]) for i in range(0,480,8)])]
print('base',sum(base))
raw=[];summary=[];orders=[]
for m in ('learn','own'):
    initial=[]
    for j in range(480):
        c=caps(j,m);r,qs,s=start(j,c)
        # Diagnostic only: can the public policy reconstruct discarded responses?
        rr,qq,ss=start(r,c)
        assert (rr,qq,ss)==(r,qs,s)
        initial.append((c,r,qs))
    for kind in ('balanced','prefix'):
        for k in range(7):
            if kind=='prefix' and k in (0,6):continue
            for cut in (False,True):
                if cut and kind=='prefix':continue
                scores=[];paths=[]
                for rev in (False,True):
                    sc=[];pp=[]
                    for j,(c,r,qs) in enumerate(initial):
                        packet=encode(r,qs,k,kind)
                        s,path,miss=resume(packet,c,rev,cut,lambda q:ans(j,q))
                        assert cut or not miss
                        sc.append(32-len(errors(j,s)));pp.append(path)
                        raw.append([m,kind,k,int(cut),int(rev),j,r,packet[1],path,sc[-1],miss,len(set(path)&set(qs))])
                    scores.append(sc);paths.append(pp)
                if m=='learn' and not cut:
                    row=[kind,k,*compare(scores[1],base)]
                    summary.append(row);print(row)
                dif=[j for j,(a,b) in enumerate(zip(*scores)) if a!=b]
                orders.append([m,kind,k,int(cut),100*sum(scores[0])/15360,*compare(scores[1],scores[0]),sum(a!=b for a,b in zip(*paths)),dif[:6]])
write('episodes','mode kind k lock reverse id representative hints moves score contradictions reasked',raw)
write('summary','kind k pct perfect win tie loss p_sign p_wiring',summary)
write('order','mode kind k lock normal_pct reverse_pct perfect_reverse win tie loss p_sign p_wiring paths_changed examples',orders)
# Policy replay and no-replay counterfactuals
control=[];review=[]
for m in ('learn','own'):
    for variant in ('replay','old','old_lock','forbid'):
        sides=[]
        for reverse in (False,True):
            sc=[]
            for j in range(480):
                c=caps(j,m);r,qs,s=start(j,c)
                hist=[(q,ans(j,q)) for q in qs]
                if variant=='replay':
                    # Discard all trial-specific state except representative and fixed capability.
                    del qs,s,hist
                    _,q2,_=start(r,c)
                    s,path,miss=resume((r,tuple(q2)),c,reverse,False,lambda q:ans(j,q))
                else:
                    s=1<<r;used=set(qs);path=[];miss=0
                    if variant=='forbid':hist=[];used=set()
                    for i,a in enumerate(([1,0] if reverse else [0,1])*3+[0,1]*2):
                        q=choose(s,a,c,used);used.add(q);v=ans(j,q);path.append(q)
                        hist.append((q,v));nxt=keep(s,q,v)
                        if not nxt:
                            miss+=1;nxt=ALL
                            for u,y in hist:nxt=keep(nxt,u,y)
                        s=nxt
                        # one irreversible action: retire complementary readout of hand 7
                        if variant=='old_lock' and i==0:used.add(q^16)
                score=32-len(errors(j,s));sc.append(score)
                if variant=='old' and m=='learn' and reverse:assert score==base[j]
                review.append([m,variant,int(reverse),j,score,path,miss])
            sides.append(sc)
        line=[m,variant,100*sum(sides[0])/15360,*compare(sides[1],sides[0]),*compare(sides[1],base)[2:]]
        print(line);control.append(line)
write('control','mode variant normal_pct reverse_pct perfect_reverse win tie loss p_sign p_wiring win_vs_old tie_vs_old loss_vs_old p_old p_wiring_old',control)
write('control_runs','mode variant reverse id score path misses',review)
paired=[]
for k in range(1,7):
    def pick(z):return [a[9] for a in raw if a[:5]==['learn','balanced',z,0,1]]
    paired.append([k,*compare(pick(k),pick(0))])
write('vs_reset','k pct perfect win tie loss p_sign p_wiring',paired)
