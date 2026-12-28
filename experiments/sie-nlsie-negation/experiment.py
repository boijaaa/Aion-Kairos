"""SIE / NL-SIE. The external evaluator owns truth; the policies receive no oracle labels."""
from functools import lru_cache
from random import Random
from typing import NamedTuple
import policy_s as S
import policy_n as N
from policy_n import MULT

SEATS={'A':'SS','B':'NN','C':'SS','D':'NN','E':'SN','F':'SN','G':'SN'}
MODES=('reject','reason','fact','random','swap')
CELLS=[('none',0)]+[(m,t) for m in MODES for t in (0,1)]
ORDER=tuple(Random(71821).sample(range(32),32))
cache=lru_cache(maxsize=32768)

def question(case,mode,order=ORDER):
    if mode in ('none','reject'):return -1
    if mode=='random':
        return next(q for q in order if any((x^case.old)>>q&1 for x in case.pool))
    return next(q for q in order if (case.old^case.y)>>q&1)

@cache
def select(p,q,bit):
    return tuple(x for x in p if x>>q&1==bit)

def notify(pool,c,mode,msg):
    if mode=='none':return pool
    if mode=='reject':return tuple(x for x in pool if x!=c.old)
    if mode=='reason':return select(pool,msg,1-((c.old>>msg)&1))
    if mode=='swap':return select(pool,msg,1-((c.alt>>msg)&1))
    if mode in ('fact','random'):return select(pool,msg,(c.y>>msg)&1)
    raise ValueError(mode)

def observe(pool,y,questions):
    for q in questions:
        if q>=0:pool=select(pool,q,(y>>q)&1)
    return pool

@cache
def split(pool,q):
    # The two orientations of the same partition receive the same label.
    if q<0:return 0
    return sum(1<<i for i,x in enumerate(pool) if (x^pool[0])>>q&1)

@cache
def alias(pool,q):
    key=split(pool,q)
    return 1 << next(k for k in range(q+1) if split(pool,k)==key)

def propose(kind,pool,hist,seat):
    if len(pool)<2:return (pool[0] if pool else -1),()
    return (S if kind=='S' else N).rank(pool,hist,seat)

class Pair(NamedTuple):
    q:int
    r:int
    left:int
    right:int
    flipped:int
    revised:int

@cache
def batch(arm,left,right,lh,rh,turn,reverse=False):
    # First commit both recommendations; the two proposals are blind to each other.
    kinds=SEATS[arm]
    solo=arm in 'AB'
    x,a=propose(kinds[0],left,lh,int(reverse))
    y,b=propose(kinds[1],right,rh,int(reverse) if solo else int(not reverse))
    if arm=='E':
        return Pair(a[0] if a else -1,b[0] if b else -1,x,y,0,0)
    assert left==right and lh==rh
    if not a:return Pair(-1,-1,x,y,0,0)
    if not solo and (turn ^ reverse):a,b=b,a
    q=a[0]
    v=left
    # A second measurement of an equivalent split carries no extra evidence.
    choices=[r for r in b if split(v,r)!=split(v,q)]
    r=choices[0] if choices else -1
    before=r
    flipped=0
    if not solo and choices:
        if x!=y:
            # Exchange the two predictions. Ask where the estimates give different answers.
            r=next((k for k in choices if ((x^y)>>k)&1),r)
        elif arm=='G':
            # Temporarily withdraw the common prediction for q in a *copy* of the pool.
            # Only an actual observation is allowed to eliminate a candidate in real state.
            counter=select(v,q,1-((x>>q)&1))
            if len(counter)>1:
                r=next(k for k in choices if split(counter,k))
                flipped=1
    return Pair(q,r,x,y,flipped,int(r!=before))

by_type={t:tuple((a,b) for s,a,b in N.circuits() if s==t) for t in MULT}
@cache
def actions(v):
    # Disjoint set of inputs assigned to each of the three legal responses.
    if not v:return (0,0,0)
    masks=[0,0,0]
    rows=[z for t in v for z in by_type[t]]
    for i in range(16):
        score=[sum(a>>i&1 for a,b in rows),sum(b>>i&1 for a,b in rows),
               sum(not ((a|b)>>i&1) for a,b in rows)]
        masks[score.index(max(score))]|=1<<i
    return tuple(masks)

@cache
def assess(v,y):
    u,w,z=actions(v)
    hit=sum(((a&u)|(b&w)|(~(a|b)&z)).bit_count() for a,b in by_type[y])
    return hit

@cache
def novel(qs):
    hist=[]
    value=0.
    for q in qs:
        if q>=0:
            value+=min((S._DISTANCE[q][k] for k in hist),default=1.)
            hist.append(q)
    return round(value,7)

def run(c,arm,mode,when,msg,reverse=False):
    # E has entirely private observations until the endpoint. The public copy v is for scoring.
    v=c.pool
    if when==0:v=notify(v,c,mode,msg)
    initial=v
    p1=batch(arm,v,v,(),(),0,reverse)
    qa,qb=p1[:2]
    mid=observe(v,c.y,(qa,qb))
    if when==1:mid=notify(mid,c,mode,msg)
    if arm=='E':
        l=observe(v,c.y,(qa,));r=observe(v,c.y,(qb,))
        if when==1:
            l=notify(l,c,mode,msg);r=notify(r,c,mode,msg)
        lh=(qa,) if qa>=0 else ()
        rh=(qb,) if qb>=0 else ()
    else:
        l=r=mid
        lh=rh=tuple(q for q in (qa,qb) if q>=0)
    p2=batch(arm,l,r,lh,rh,1,reverse)
    qc,qd=p2[:2]
    end=observe(mid,c.y,(qc,qd))
    if mode!='swap':assert c.y in end
    qs=(qa,qb,qc,qd)
    ok=int(end==(c.y,))
    escape=int(c.y in end and c.old not in end)
    step=0 if initial==(c.y,) else 1 if mid==(c.y,) else 2 if ok else 3
    parts=0
    for q in qs:
        if q>=0:parts|=alias(c.pool,q)
    # Count retained, uncompressed evidence/communication payload. A query+bit uses 1 byte,
    # a full answer sheet 4 bytes. Fixed grammar, initial pool, routing and headers excluded.
    count=sum(q>=0 for q in qs)
    posted=0 if mode=='none' else 4 if mode=='reject' else 5 if mode in ('reason','swap') else 1
    shared=sum(u.q>=0 for u in (p1,p2)) if arm in 'CDFG' else 0
    size=count+posted+8*shared
    return [c.i,mode,when,arm,msg,*qs,len(initial),len(mid),len(end),ok,escape,assess(end,c.y),
            c.w,len(c.pool),int(c.y not in end),int(len(end)==1 and not ok),step,
            count,novel(qs),size,parts,p1.left,p1.right,p2.left,p2.right,
            p1.flipped+p2.flipped,p1.revised+p2.revised,int(mid==(c.y,))]
HEADER='id mode when arm msg qa qb qc qd n0 n1 n2 ok escape hit w start lost false step used novelty bytes parts h1 h2 h3 h4 flip revised midok newparts onlypair'.split()
def block(c,mode,when,reverse=False,order=ORDER):
    msg=question(c,mode,order)
    rows=[run(c,a,mode,when,msg,reverse) for a in SEATS]
    single=rows[0][23]|rows[1][23]
    for row in rows:
        row.extend([(row[23]&~single).bit_count(),int(row[12] and not rows[0][12] and not rows[1][12])])
    return rows
