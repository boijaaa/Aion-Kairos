"""The environment and external scorer. Not imported by the policy learner."""
from itertools import combinations, permutations, product
from collections import defaultdict, deque
from functools import lru_cache
from random import Random
import json,hashlib
from pathlib import Path
from vendor.epistemic import engine as ee
from vendor.aion import bits as ak

ROOT=Path(__file__).resolve().parent
for e in json.loads((ROOT/'sources.json').read_text()):
    if hashlib.sha256((ROOT/e['file']).read_bytes()).hexdigest()!=e['sha256']:raise ValueError('source')
ALL=(1<<256)-1
X=tuple(sum(((x>>i)&1)<<x for x in range(256)) for i in range(8))
H=ee.hypotheses('')
BASE={v:i for i,(v,_,_) in enumerate(H)}
PRE=[v for v,_,k in H if k<=3]
WIRES=list(permutations(range(8),2))
ORIGINAL=256

def probe_ids():
    # Transpose the experiment: an input row is a member and an entire
    # predictor is a question. Choose by the output split on the largest
    # remaining group. The schedule does not depend on a secret target.
    ak.M=[v for v,_,_ in H]
    ids=list(range(64))
    groups=[ALL]
    for lo,hi in ((64,512),(512,4152),(4152,len(H))):
        ak.Q=range(lo,hi)
        for t in range(12):
            s=max(groups,key=int.bit_count)
            q=ak.choose(s,t%2,(True,True),ids)
            ids.append(q)
            groups=[child for g in groups for bit in (0,1) if (child:=ak.keep(g,q,bit))]
    return ids
PROBES=probe_ids()

def matrix(mask):
    # Lookup address 4*A + 2*B + P. Each quadrant is a unary map on P.
    return tuple((mask>>(2*i))&3 for i in range(4))

def transform(p,x,y,f):
    out=0
    for k,value in enumerate(matrix(f)):
        zone=(x if k&2 else ALL^x)&(y if k&1 else ALL^y)
        out|=zone & (0,ALL^p,p,ALL)[value]
    return out

def bank_for(pair,mask):
    # Evaluator-only exact batching. Every possible complete program gets
    # an implicit accept/reject bit. No pointwise outcomes enter the learner.
    a,b=map(X.__getitem__,pair)
    zones=[]
    for k in range(4):
        zone=mask&(a if k&2 else ALL^a)&(b if k&1 else ALL^b)
        raw=defaultdict(int)
        for i,v in enumerate(PRE): raw[zone&v]|=1<<i
        zones.append((zone,dict(raw)))
    return zones

def options(target,zones,full=None):
    if full is None: full=(1<<len(PRE))-1
    result=[(0,full)]
    for k,(z,idx) in enumerate(zones):
        t=target&z
        vals=(full if not t else 0, idx.get(z^t,0),idx.get(t,0),full if t==z else 0)
        result=[(f+(v<<(k*2)),q) for f,p in result for v,w in enumerate(vals) if (q:=p&w)]
        if not result:return []
    return [(f,(p&-p).bit_length()-1) for f,p in result]

def taskset():
    # All targets are on the full cube. Only the environment knows the
    # expressions. Training and test differ in the structure of the inner
    # formula, independent of renaming. Standard controls use five inputs.
    rng=Random(73911)
    tasks=[]
    seen=set()
    for phase,counts in [('train',96),('test',64),('novel',48)]:
        for family in (['plain','join','meet','odd'] if phase!='novel' else ['majority','alternating']):
            made=0
            while made<counts:
                a,b,c,d,u,v=rng.sample(X,6)
                t=rng.randrange(2)
                if phase=='train':
                    p=[(a|b)&c&d, (a&b)|c|d][t]
                    normal=[((a|b)&c&d)|u,((a&b)|c|d)&u][t]
                else:
                    p=[(a&b)|(c&d), (a|b)&(c|d)][t]
                    normal=[((a&b)|(c&d))&u,((a|b)&(c|d))|u][t]
                value={'plain':normal,'join':p|u|v,'meet':p&u&v,'odd':p^u^v,
                       'majority':(u&v)|(p&(u|v)),'alternating':(u&~v)|(~u&p)}[family]&ALL
                if value in seen:continue
                seen.add(value)
                tasks.append((phase,family,value,ALL))
                made+=1
    return tasks

def triangle():
    # Construct the previous mathematical problem from binary columns only.
    def kind(x):
        for i,z in enumerate(x):
            if x.count(z)==1:return i+1
        return 0
    @lru_cache(None)
    def dist(n,k,mask):
        edges=set()
        for w in product((0,1),repeat=3):
            for r in mask:
                t=list(w);t[r]^=1
                edges.add((kind(w),kind(t)))
        g=(n-3*k,k,k,k)
        q=deque([g]); ds={g:0}
        while q:
            h=q.popleft()
            for i,l in sorted(edges):
                if not h[i]:continue
                a=list(h);a[i]-=1;a[l]+=1
                b=tuple(a)
                if b not in ds:ds[b]=ds[h]+1;q.append(b)
        return ds
    raw={}
    for n in range(3,13):
        for k in range(1,n//3+1):
            d,*pairs=[dist(n,k,m) for m in [(0,1,2),(0,1),(0,2),(1,2)]]
            for h in sorted(d):
                u,*xs=h
                values=[3*k-sum(xs)]+[z-k for z in sorted(xs)]
                for j in range(1,n+1):
                    code=sum((int(v>=j)+2*int(v<=-j))<<(2*i) for i,v in enumerate(values))
                    bit=int(min(p[h] for p in pairs)-d[h]>=j)
                    if code in raw and raw[code][0]!=bit:raise ValueError('inconsistent code')
                    raw.setdefault(code,(bit,h,k,j))
    mask=sum(1<<i for i in raw)
    t=sum(a<<i for i,(a,*_) in raw.items())
    return ('triangle','triangle',t,mask),raw

def outcome(t,m,w):
    if w[0]==ORIGINAL: v=H[w[1]][0]
    else: v=transform(PRE[w[1]],X[w[2]],X[w[3]],w[0])
    return ((v^t)&m).bit_count()

def grade(tasks, capped=False):
    wins=[{} for _ in tasks]
    for i,(_,_,t,m) in enumerate(tasks):
        candidate=BASE.get(t) if m==ALL else next((j for j,(v,_,_) in enumerate(H) if not (t^v)&m),None)
        if candidate is not None:wins[i][ORIGINAL]=(ORIGINAL,candidate)
    for mask in sorted({task[-1] for task in tasks}):
        group=[(i,t) for i,(_,_,t,m) in enumerate(tasks) if m==mask]
        for j,pair in enumerate(WIRES):
            zones=bank_for(pair,mask)
            if capped:
                # A uniform sample of syntactic positions shared across tables
                # in the same wiring, exactly len(H) positions in all.
                count=len(H)//len(WIRES)+int(j<len(H)%len(WIRES))
                keep=sum(1<<x for x in Random(11353+j).sample(range(len(PRE)),count))
                z,ix=zones[0]
                zones[0]=(z,{v:b&keep for v,b in ix.items()})
            for i,t in group:
                for f,q in options(t,zones,keep if capped else None):
                    wins[i].setdefault(f,(f,q,*pair))
    for (_,_,target,m),result in zip(tasks,wins):
        for f,w in result.items():
            if outcome(target,m,w): raise ValueError('witness')
    return wins

def errors(t,m):
    return [((t^H[p][0])&m).bit_count() for p in PROBES]

def success_mask(win):
    return sum(1<<f for f in win)
