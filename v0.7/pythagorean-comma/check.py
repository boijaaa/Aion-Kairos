"""Replay results/runs.csv in plain Python, looking at every circuit one by one, and count the steps of results/structure.csv with sets.
Does not use gcc, engine.c or run.py. Python 3.10+."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
import json
from pathlib import Path
from itertools import combinations
M64=2**64-1
class Dice:
    def __init__(self,s): self.s=s&M64
    def __call__(self):
        self.s=x=(self.s+0x9E3779B97F4A7C15)&M64
        x=(x^x>>30)*0xBF58476D1CE4E5B9&M64; x=(x^x>>27)*0x94D049BB133111EB&M64
        return ((x^x>>31)>>11)*2.0**-53
def table(ni):
    parts=[(a,b,x,y,z) for a in combinations(range(ni),2) for b in combinations(range(ni+1),2) for x in (0,1) for y in (0,1) for z in (0,1)]
    gate=lambda s,t,either: s|t if either else s&t
    def end(c,x,flip):
        v=[x>>(ni-1-i)&1 for i in range(ni)]; v.append(gate(v[c[0][0]],v[c[0][1]],c[2])^(flip==1))
        return gate(v[ni],gate(v[c[1][0]],v[c[1][1]],c[3])^(flip==2),c[4])
    ans=[]
    for c in parts:
        o=[[end(c,x,f) for x in range(2**ni)] for f in range(3)]; ans.append([o[0],[int(a!=b) for a,b in zip(o[0],o[1])],[int(a!=b) for a,b in zip(o[0],o[2])]])
    return parts,ans
WORLD={}
def world(ni):
    if ni not in WORLD:
        parts,ans=table(ni); far=lambda a,b:4-len(set(a[0])&set(b[0]))-len(set(a[1])&set(b[1]))+sum(p!=q for p,q in zip(a[2:],b[2:]))
        d=[[far(a,b) for b in parts] for a in parts]; fixed={(k,x) for k in range(3) for x in range(2**ni) if len({a[k][x] for a in ans})==1}
        WORLD[ni]=ans,d,[[j for j,y in enumerate(r) if y==1] for r in d],fixed
    return WORLD[ni]
def play(ni,facts,parts,call,count,hear,start,right,odd,mark,checks,seed,pick=0):
    ans,dist,near,fixed=world(ni) if not facts else ([],[],[],set()); u,X,people=Dice(seed),2**ni,range(12)
    places=[(k,x) for k in range(3) for x in range(X)]
    for _ in range(3): u()
    def shuffled(items):
        items=list(items)
        for i in range(len(items)-1,0,-1):
            j=int(u()*(i+1)); items[i],items[j]=items[j],items[i]
        return items
    looks=[shuffled(range(X)) for _ in people]; known=[{} for _ in people]
    if facts:
        truth=[[int(u()<.5) for _ in range(X)] for _ in range(3)]; mind=[[[0]*X for _ in range(3)] for _ in people]
        for g in range(4):
            for k in range(3):
                for x in range(X):
                    h=u()<right
                    for i in range(3): mind[g*3+i][k][x]=truth[k][x] if h!=(u()<odd) else 1-truth[k][x]
        true_circuit=0
    else:
        true_circuit=int(u()*len(ans)); truth,head=ans[true_circuit],[]
        for g in range(4):
            h=int(u()*len(ans))
            for i in range(3):
                q=h
                for _ in range(start): q=near[q][int(u()*len(near[q]))]
                head.append(q)
    says=(lambda p,k,x:mind[p][k][x]) if facts else (lambda p,k,x:ans[head[p]][k][x])
    ok=lambda p,k,x:says(p,k,x)==truth[k][x]
    fits=lambda c,f:all(ans[c][k][x]==v for (k,x),v in f.items())
    closest=lambda c,f:min((dist[c][j],j) for j in range(len(ans)) if fits(j,f))[1]
    def tell(p,k,x):
        if (k,x) in known[p]: return
        known[p][k,x]=truth[k][x]
        if facts: mind[p][k][x]=truth[k][x]
        elif says(p,k,x)!=truth[k][x]: head[p]=closest(head[p],known[p])
    def sure(p):
        if facts: return set(known[p])
        pool=[c for c in range(len(ans)) if fits(c,known[p])]
        return {(k,x) for k,x in places if (k,x) not in fixed and len({ans[c][k][x] for c in pool})==1}
    log=[]; out={k:[] for k in ('err','perfect','split','cerr','cperfect','csplit')}
    def note(*row): log.append((*row,*([sum(mind[p][k][x]!=truth[k][x] for k,x in places) for p in people] if facts else head)))
    errors=lambda:sum(not ok(p,k,x) for p in people for k,x in places)
    def state():
        e=errors(); out['err'].append(e/12); out['perfect'].append(int(e==0))
        out['split'].append(sum(len({says(g*3+i,k,x) for i in range(3)})>1 for g in range(4) for k,x in places)/4)
    note(3,true_circuit,0,0,0); state()
    for sec,part in enumerate(parts):
        if sec==len(parts)-1:
            blind=[(g,k,x) for g in range(4) for k,x in places if not any(ok(g*3+i,k,x) for i in range(3)) and any(ok(p,k,x) for p in people)]
        units=[un for un in ([p for p in people if part[p]==i] for i in range(12)) if un]
        if sec==mark:
            before=[{q for q in places if ok(p,*q)} for p in people]; knew=[sure(p) for p in people]; after=[None]*12; knows=[None]*12
            cat=[[0]*5 for _ in people]; tot=dict.fromkeys(('allright','allwrong','own','got','made'),0)
        for un in units:
            if call[sec]:
                pooled={}
                for p in un: pooled.update(known[p])
                if facts:
                    for k,x in places:
                        yes=sum(mind[p][k][x] for p in un)
                        if call[sec]==1 and (k,x) in pooled: v=pooled[k,x]
                        else: v=int(2*yes>len(un) or (2*yes==len(un) and u()<.5))
                        for p in un:
                            if call[sec]==1 or (k,x) not in known[p]: mind[p][k][x]=v
                else:
                    pool=[c for c in range(len(ans)) if call[sec]==2 or fits(c,pooled)]
                    mid=min((sum(dist[head[p]][c] for p in un),max(dist[head[p]][c] for p in un),c) for c in pool)[2]
                    for p in un: head[p]=mid if call[sec]==1 else closest(mid,known[p])
                if call[sec]==1:
                    for p in un: known[p]=dict(pooled)
                note(1,un[0],len(un),int(call[sec]==2),0)
            if sec==mark:
                anyone=set().union(*(before[p] for p in un)); everyone=set(places).intersection(*(before[p] for p in un)); knew_any=set().union(*(knew[p] for p in un))
                for p in un:
                    a=after[p]={q for q in places if ok(p,*q)}; b=before[p]; z=knows[p]=sure(p)
                    cat[p]=[len(b&a),len(b-a),len((a-b)&anyone),len(a-anyone),len(set(places)-a-b)]
                    for key,v in (('allright',everyone-a),('allwrong',set(places)-anyone),('own',knew[p]),('got',(z&knew_any)-knew[p]),('made',z-knew_any)): tot[key]+=len(v)/12
            for me in un:
                k=me%3
                for _ in range(count[sec][me]):
                    open_=[x for x in looks[me] if (k,x) not in known[me] and (k,x) not in fixed]
                    split=[x for x in open_ if any(says(p,k,x)!=says(me,k,x) for p in un)]
                    if not open_: note(0,me,-1,-1,-1); continue
                    x=(split or open_)[0]
                    for p in (people if hear else un): tell(p,k,x)
                    note(0,me,k,x,truth[k][x])
        if sec==mark:
            b=set().union(*before); a=set().union(*after)
            kn=set().union(*knew); out.update(tot,cat=cat,wown=len(kn),wmade=len(set().union(*knows)-kn),some=len(b),gone=len(b-a),none=len(places)-len(b),born=len(a-b))
        state()
    if mark<0: out.update(dict.fromkeys(('allright','allwrong','own','got','made','wown','wmade','some','gone','none','born'),0),cat=[[0]*5 for _ in people])
    out.update(blind0=len(blind),found=sum(any(ok(g*3+i,k,x) for i in range(3)) for g,k,x in blind),spread=sum(all(ok(g*3+i,k,x) for i in range(3)) for g,k,x in blind))
    def tally():
        e=errors(); out['cerr'].append(e/12); out['cperfect'].append(int(e==0)); out['csplit'].append(sum(len({says(p,k,x) for p in people})>1 for k,x in places))
    tally(); used=set()
    for _ in range(checks):
        best,place,ties=0,None,0
        for q in places:
            if q in used: continue
            yes=sum(says(p,*q) for p in people); m=min(yes,12-yes)
            if m>best: best,place,ties=m,q,1
            elif m and m==best:
                ties+=1
                if u()*ties<1: place=q
        if place is None and pick and not facts:
            ties,top=0,0
            pools=[[c for c in range(len(ans)) if fits(c,known[p])] for p in people]
            for q in places:
                if q in fixed: continue
                v=0
                for p in people:
                    a=sum(ans[c][q[0]][q[1]] for c in pools[p]); v=max(v,min(a,len(pools[p])-a)/len(pools[p]))
                if any(q not in known[p] for p in people):
                    if v>top: place,top,ties=q,v,1
                    elif v>0 and v==top:
                        ties+=1
                        if u()*ties<1: place=q
            if place is None: ties=0
        if place is None:
            for q in places:
                if q not in fixed and any(q not in known[p] for p in people):
                    ties+=1
                    if u()*ties<1: place=q
        if place is None: note(2,-1,-1,-1,-1); tally(); continue
        used.add(place)
        for p in people: tell(p,*place)
        note(2,best,*place,truth[place[0]][place[1]]); tally()
    return log,out


HERE = Path(__file__).resolve().parent


def steps_to_all(unit, limit=30):
    has = [{n} for n in range(12)]
    for step in range(1, limit + 1):
        place = (lambda n: n // 3) if step % 2 else (lambda n: unit[n])
        has = [set().union(*(has[q] for q in range(12) if place(q) == place(n))) for n in range(12)]
        if all(len(h) == 12 for h in has):
            return str(step)
    return ''


if __name__ == '__main__':
    csv.field_size_limit(10 ** 9)
    runs = steps = 0
    with (HERE / 'results' / 'runs.csv').open(encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f):
            log, out = play(**json.loads(r['settings']))
            assert log == [tuple(int(x) for x in s.split()) for s in r['steps'].split(';')], r['run']
            for key, want in json.loads(r['measured']).items():
                got = [x for y in out[key] for x in y] if key == 'cat' else out[key] if isinstance(out[key], list) else [out[key]]
                assert len(got) == len(want) and all(abs(a - b) < 1e-6 for a, b in zip(got, want)), (r['run'], key)
            runs, steps = runs + 1, steps + len(log)
    print('replayed', runs, 'runs,', steps, 'steps and all their measured numbers: identical')
    with (HERE / 'results' / 'structure.csv').open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        unit = [next(i for i, u in enumerate(r['units'].split()) if c in u) for c in 'ABCDEFGHIJKL']
        assert steps_to_all(unit) == r['steps_until_all_have_all'], r
    print('steps of', len(rows), 'regroupings: identical')
