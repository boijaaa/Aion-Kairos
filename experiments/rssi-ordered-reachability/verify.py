"""Independent integer checks, plus unrestricted reachability and cut witnesses."""
if not __debug__: raise SystemExit("Verification requires assertions.")
from pathlib import Path
import csv
from fractions import Fraction as F
from collections import defaultdict
P=Path(__file__).resolve().parent
def read(name):
    with (P/name).open(encoding='utf8') as f:
        return list(csv.DictReader(f))
def save(name,data):
    with (P/name).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n')
        w.writeheader()
        w.writerows(data)
def binary(variant):
    x=[0]*16
    for row in read('features.csv'):
        tag=row['id']
        if (variant!='all16' and tag=='06') or variant=='without_'+tag:continue
        for i in map(int,row['repos'].split()):x[i]|=1<<int(tag)
    return x
def fraction(x,y):
    return (x^y).bit_count(),max(1,(x|y).bit_count())
def gate(x,y,z,metric,f):
    if metric=='scalar':
        a,b=fraction(x,z);c,d=fraction(y,z)
        num,den=abs(a*d-c*b),b*d
    elif metric=='jaccard':num,den=fraction(x,y)
    else:num,den=(x^y).bit_count(),15
    return num*f.denominator<=den*f.numerator
x=binary('main')
orders={'original':list(range(16)),'first_commit':[0,1,2,4,5,6,3,*range(7,16)]}
sweep=read('sweep.csv')
for r in sweep:
    q=binary(r['variant'])
    f=F(r['lower'])
    omit={r['removed']}
    if r['variant'].startswith('collapse_'):omit.update(r['variant'][9:].split())
    selected=[0]
    for i in orders[r['order']][1:]:
        if str(i) not in omit and gate(q[selected[-1]],q[i],q[15],r['metric'],f):selected.append(i)
    assert selected==list(map(int,r['path'].split()))
    assert int(r['arrived'])==int(selected[-1]==15)
print(len(sweep),'traces verified with bit masks and integer comparisons.')
# Count subsequences by propagating counts of retained / omitted branches.
answers=read('subsets.csv')
graph=[]
for f in sorted({F(r['threshold']) for r in answers}):
    neighbors=[{j for j in range(16) if gate(v,x[j],x[15],'jaccard',f)} for v in x]
    for drop in [None,*range(1,15)]:
        ways={0:1}
        for j in range(1,15):
            if j==drop:continue
            nxt=defaultdict(int,ways)
            for i,n in ways.items():
                nxt[j if j in neighbors[i] else i]+=n
            ways=nxt
        count=sum(n for i,n in ways.items() if 15 in neighbors[i])
        key='successful_all' if drop is None else 'successful_without_i'
        assert {int(r[key]) for r in answers if F(r['threshold'])==f and
                (drop is None or int(r['removed'])==drop)}=={count}
        reachable={0}
        while True:
            new=reachable.union(*(neighbors[i] for i in reachable))-{drop}
            if new==reachable:break
            reachable=new
        graph.append(dict(threshold=str(f),removed='none' if drop is None else drop,
                          any_order=int(15 in reachable),ordered_subset=int(count>0),
                          reachable_ids=' '.join(map(str,sorted(reachable)))))
        assert count==0 or 15 in reachable
        if f==F(3,4) and drop==12:assert reachable=={0,1,2,3,4,5,6,8}
save('graph.csv',graph)
print('All deletion counts verified by dynamic programming.')
# Rooted, forward-only relationship record, older -> newer.
seen={0}
for e in sorted(read('ties.csv'),key=lambda r:int(r['source'])):
    if int(e['target']) in seen:seen.add(int(e['source']))
assert seen=={0,3,4,5,6,8}
print('Recorded transfer edges reachable from 0:',sorted(seen))
