"""Offline inverse selection on As You Wish III. No queries by the strict decoder."""
from functools import cache
from itertools import combinations
from csv import DictReader,writer
from pathlib import Path
from types import SimpleNamespace as NS
from collections import Counter,defaultdict
import sources as sim
from sources import T,X,UP,DOWN,ID,ONE,SAFE,ALL
from odc_parity import solve,validate_certificate
from sie_core import Model,State,Action,Explorer

D=Path(__file__).resolve().parent
C=Counter(ID)
@cache
def offers(w):
    # Simulate the old professor against the old bird on each possible table.
    first=[None]*16; last=[None]*16; best=[2]*16
    possible={}
    for p,q in sim.reports(w):
        h=ONE[p]&~ONE[q]
        for pool in combinations([i for i in X if i not in (p,q)],3):
            key=(p,q,*pool)
            a,tr=sim.audit(h,w,pool)
            mask=sim.play(w,a)
            possible[key]=mask
            for x in X:
                v=(mask>>x)&1
                if v<best[x]:
                    best[x]=v
                    first[x]=key
                if v==best[x]:
                    last[x]=key
    return first,last,best,possible

def support(w,x,key,kind):
    if kind=='facts': return True
    f,l,b,possible=offers(w)
    if kind=='exact': return key==f[x]
    if kind=='optimal': return key in possible and (possible[key]>>x)&1==b[x]
    raise ValueError(kind)

@cache
def check(w,obs,compatible):
    # Each edge records the parity to a reference. Reintroduce all candidate
    # table values and the predicted consistency of the selection event.
    nodes=[NS(id=str(i)) for i in range(17)]+[NS(id='ref')]
    def edge(k,i,v):
        return NS(id=k+str(i),left='ref',right=str(i),twist=v,
                  origin='internal',relation='xor',evidence_ids=(),explanation=k)
    edges=[edge('given',i,v) for i,v in obs]+[edge('required',16,1)]
    edges.extend(edge('hyp',i,y) for i,y in enumerate(T[w]))
    edges.append(edge('selection',16,int(compatible)))
    r=solve(nodes,edges)
    assert validate_certificate(nodes,edges,r)
    return r['consistent']

@cache
def decode(x,key,extra,kind):
    p,q,*pool=key
    obs=((p,1),(q,0))+extra
    # Reject trivially incompatible pairs before constructing ODC certificates.
    mask=ONE[p]&~ONE[q]
    return sum(1<<w for w in range(68) if mask>>w&1 and
               check(w,obs,support(w,x,key,kind)))

@cache
def sie_action(h,x):
    # A guaranteed success on a table dominates a fractional change of
    # resilience. A tie is broken by how often a response preserves output.
    n=h.bit_count()
    model=Model(State({'safe':0.,'survival':0.}),horizon=1)
    engine=Explorer(model)
    acts=[]
    for j,y in enumerate(UP[x]):
        k=(SAFE[y]&h).bit_count()
        r=sum((ONE[z]&h).bit_count() for z in DOWN[y])/(len(DOWN[y])*n)
        acts.append(Action(str(j),deltas={'safe':k/n,'survival':r/(2*n)},cost=0.))
    ranked,_=engine.rank(acts)
    return UP[x][int(ranked[0].action.name)] if ranked else UP[x][0]

@cache
def win(w,h,sie):
    if not sie: return sim.play(w,h)
    moves=[sie_action(h,x) for x in X]
    v=T[w]
    for _ in range(5):
        v=tuple(min(v[z] for z in DOWN[y]) for y in moves)
    return sum(z<<i for i,z in enumerate(v))

@cache
def known(h):
    return ''.join('1' if h&s==h else '0' if not h&s else '?' for s in ONE)
def read(f):
    with (D/f).open() as src:return list(DictReader(src))

def run():
    dos=read('dossiers.csv')
    old=read('previous.csv')
    assert len(dos)==1088 and len(old)==7680
    records=[]
    modes=[('strict','facts'),('strict','optimal'),('strict','exact'),
           ('replay','facts'),('replay','optimal'),('replay','exact'),
           ('reverse','exact'),('reverse','optimal')]
    for w,t in enumerate(T):
        first,last,_,_=offers(w)
        for x in X:
            d=dos[16*w+x]
            key=tuple(int(d[k]) for k in ('positive','negative','pool1','pool2','pool3'))
            assert key==first[x]
            oracle=(sim.play(w,1<<w)>>x)&1
            for src,kind in modes:
                given=last[x] if src=='reverse' else key
                p,q,*pool=given
                extra=()
                if src=='replay':
                    extra=tuple((int(d[k]),t[int(d[k])]) for k in ('test1','test2'))
                h=decode(x,given,extra,kind)
                fallback=int(not h)
                if not h: h=decode(x,given,extra,'facts')
                truth=int(bool(h>>w&1))
                if src!='reverse' or kind!='exact': assert truth
                # Outside both the reports and the entire pool, exactly 11 entries.
                pattern=''.join('-' if i in given else v for i,v in enumerate(known(h)))
                num=pattern.count('0')+pattern.count('1')
                errors=sum(v in '01' and int(v)!=t[i] for i,v in enumerate(pattern))
                direct=(win(w,h,False)>>x)&1
                enhanced=(win(w,h,True)>>x)&1
                assert max(direct,enhanced)<=oracle
                records.append([src,kind,w,C[w],x,*given,h.bit_count(),fallback,truth,
                                pattern,num,errors,oracle,direct,enhanced,sie_action(h,x)])
    names='setting model table copies start p q c1 c2 c3 hypotheses fallback truth_present omitted certain errors oracle original_rule sie first_move'.split()
    with (D/'trials.csv').open('w',newline='') as f:
        wr=writer(f);wr.writerow(names);wr.writerows(records)
    ref={(r[2],r[4]):r[17] for r in records if r[:2]==['replay','facts']}
    assert all(ref[int(a['type']),int(a['start'])]==int(a['professor']) for a in old)
    with (D/'summary.csv').open('w',newline='') as f:
        wr=writer(f)
        wr.writerow('setting model identified certain errors fallback excluded old_policy bird gained lost professor unique_bird'.split())
        for s,k in modes:
            rows=[r for r in records if r[:2]==[s,k]]
            def count(fn): return sum(r[3]*fn(r) for r in rows)
            def baseline(r):return ref[r[2],r[4]]
            wins=count(lambda r:r[18])
            line=[s,k,count(lambda r:r[10]==1 and r[12]),count(lambda r:r[14]),
                  count(lambda r:r[15]),count(lambda r:r[11]),count(lambda r:1-r[12]),
                  count(lambda r:r[17]),wins,count(lambda r:r[18]>baseline(r)),
                  count(lambda r:r[18]<baseline(r)),7680-wins,sum(r[18] for r in rows)]
            print(*line);wr.writerow(line)
if __name__=='__main__': run()
