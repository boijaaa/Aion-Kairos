"""Independent replay of example trajectories in Python, plus aggregate checks."""
if not __debug__:
    raise SystemExit("Checks require assertions. Disable -O and PYTHONOPTIMIZE.")

from collect import orders
from circuits import R
from itertools import combinations
from functools import cache
from pathlib import Path
import csv, gzip
out=Path('results')
P=list(map(set,combinations(range(4),2)));Q=list(map(set,combinations(range(5),2)))
@cache
def d(a,b):
    return 4-len(P[a//80]&P[b//80])-len(Q[a//8%10]&Q[b//8%10])+((a^b)&7).bit_count()
def middle(a,b,fit):
    if R[a][:32]==R[b][:32]:return min(a,b)
    return min(fit,key=lambda z:(d(a,z)+d(b,z),abs(d(a,z)-d(b,z)),z))
const={q for q in range(32) if len({r[q] for r in R})==1}
looks=list(orders())
def replay(r):
    y=R[int(r['true_id'])]
    a,b=int(r['a0']),int(r['b0'])
    seen=set();fit=list(range(480))
    seq=looks[int(r['order'])]
    audit=[]
    for i,(q,v) in enumerate(zip(map(int,r['questions'].split()),map(int,r['values']))):
        assert v==y[q] and q not in seen
        bank=i%2
        allowed=set(range(16*bank,16*(bank+1)))-seen
        if i>=12 and r['probe']=='random': bank=2;diff=set()
        else:diff={k for k in allowed if R[a][k]!=R[b][k]}
        opts=diff or allowed-const or allowed
        assert q==next(k for k in seq[bank*32:bank*32+32] if k in opts)
        seen.add(q)
        fit=[z for z in fit if R[z][q]==v]
        if R[a][q]!=v:a=min(fit,key=lambda z:d(a,z))
        if R[b][q]!=v:b=min(fit,key=lambda z:d(b,z))
        if i in (11,17):
            assert [a,b,middle(a,b,fit)]==[int(r[h+str(i+1)]) for h in 'abm']
        if i>=12:audit.append(q)
    assert len(seen)==18
    me,peer=('a','b') if r['self']=='A' else ('b','a')
    def failed(h):return any(R[int(r[h+'12'])][q]!=y[q] for q in audit)
    x,z=failed(me),failed(peer)
    assert int(r['role_failed'])==x and int(r['peer_failed'])==z
    def good(h):return all(R[int(r[h+r['stage']])][q]==y[q] for q in set(range(32))-seen)
    old=good(me if z else 'm')
    new=good('m' if x==z else peer if x else me)
    assert old!=new and (r['effect']=='fix')==new
if __name__=='__main__':
    ex=list(csv.DictReader(open(out/'examples.csv')))
    for r in ex:replay(r)
    print('Replayed',len(ex),'trajectories')
    for r in csv.DictReader(open(out/'summary.csv')):
        assert int(r['n'])==36559760
        assert abs(float(r['both'])-float(r['peer_only'])-float(r['diff_pp']))<1e-10
        assert int(r['fix'])+int(r['harm'])<=int(r['changed'])
    for r in csv.DictReader(open(out/'trigger.csv')):
        if r['subset']=='same_at_12' and r['policy']=='self_always':
            assert int(r['fixes'])==int(r['harms'])==0
    print('Aggregate checks OK')
