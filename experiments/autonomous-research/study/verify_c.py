"""Independent enumeration for track C, round 3, from the original 480 rows."""
import csv
import sys
from pathlib import Path
from functools import cache

if not __debug__:
    raise SystemExit("Please enable assertions.")
base = Path(__file__).resolve().parent / "C"
sys.path.insert(0, str(base))
from bits import R
rows = [tuple(r[:32]) for r in R]
all_ids = tuple(range(len(R)))

@cache
def counts(ids):
    return tuple(map(sum,zip(*(rows[i] for i in ids)))) if ids else (0,)*32

def memory(i):
    group=all_ids
    used=set()
    values=[]
    for side in [0,1]*3:
        q=min((x for x in range(side*16,side*16+16) if x not in used),
              key=lambda x: abs(2*counts(group)[x]-len(group)))
        used.add(q)
        values.append(rows[i][q])
        group=tuple(k for k in group if rows[k][q]==values[-1])
    return tuple(values)

def check(mask,assumed):
    selector = tuple(map(int,mask))
    remembered = [sum(a*b for a,b in zip(selector,record))%2 for record in history]

    @cache
    def inspect(kept, group, used):
        weights=[100-assumed if remembered[k]==kept else assumed for k in group]
        total=sum(weights)
        if not total:
            return None,None
        support=[sum(w*rows[k][q] for w,k in zip(weights,group)) for q in range(32)]
        if len(used)==10 or all(n in [0,total] for n in support):
            return None,tuple(int(v*2>total) for v in support)
        side=[1,0,1,0,1,0,0,1,0,1][len(used)]
        q=min((q for q in range(side*16,side*16+16) if q not in used),key=lambda q:abs(total-2*support[q]))
        return q,None

    scores=[]
    for flip in [0,1]:
        score=0
        for i in all_ids:
            group=all_ids
            used=()
            while True:
                q,output=inspect(remembered[i]^flip,group,used)
                if q is None:
                    score+=int(rows[i]==output)
                    break
                group=tuple(k for k in group if rows[k][q]==rows[i][q])
                used=used+(q,)
        scores.append(score)
    inspect.cache_clear()
    return scores

history = [memory(i) for i in all_ids]
with (base/'summary3.csv').open(encoding='utf8',newline='') as stream:
    data=list(csv.DictReader(stream))
assert len(data)==18
for row in data:
    a,b=check(row['mask'],int(row['assumed_pct']))
    assert [a,b]==[int(row['perfect_clean']),int(row['perfect_flip'])]
    for r in [1,5,10,20]:
        assert abs(((100-r)*a+r*b)/480-float(row[f'expected{r}_pct'])) < 0.000051
print('C3 verified with a separate list-based implementation: 18 settings x 2 states x 480 circuits.')
