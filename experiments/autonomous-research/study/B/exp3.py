"""Optimize on each observable transcript. No true ID is passed to the optimizer."""
from functools import lru_cache
from collections import defaultdict
import sys, csv
from common import cases, path, resolved
from circuit import Q, M, R, members

def optimum(start,blocked):
    masks = [set(M[q] for q in Q if q//16==a and q not in blocked) for a in (0,1)]

    @lru_cache(None)
    def value(s,d):
        n = s.bit_count()
        if resolved(s):
            return n
        if d == 0:
            return 0
        # Already asked questions are constant on this subset. A split is
        # at least as good as a constant question, since its answer can be ignored.
        cuts = {min(s&m,s&~m) for m in masks[(5-d)%2]} - {0}
        if not cuts:
            return value(s,d-1)
        best = 0
        for a in sorted(cuts,key=lambda a:abs(n-2*a.bit_count())):
            b = s^a
            x = value(a,d-1)
            if x + b.bit_count() > best:
                best = max(best,x+value(b,d-1))
            if best == n:
                break
        return best

    score = value(start,5)
    value.cache_clear()
    return score

groups = defaultdict(list)
for j,flip,s,seen in cases():
    record = tuple((q,R[j][q]^(t==flip)) for t,q in enumerate(seen))
    groups[record].append((j,s))

w = csv.writer(sys.stdout,lineterminator='\n')
w.writerow('transcript total greedy_forbid greedy_allow optimal_forbid optimal_allow'.split())
rows = []
for record,group in sorted(groups.items()):
    s = group[0][1]
    assert all(z == s for _,z in group)
    assert sorted(j for j,_ in group) == list(members(s))
    seen = [q for q,y in record]
    greedy = [sum(resolved(list(path(j,s,seen,allow,5))[-1][0]) for j,_ in group)
              for allow in (False,True)]
    f, a = (optimum(s,block) for block in (seen,()))
    assert f>=greedy[0] and a>=max(f,greedy[1])
    row = [len(group),*greedy,f,a]
    rows.append(row)
    w.writerow([''.join(str(y) for q,y in record),*row])
w.writerow(['total',*map(sum,zip(*rows))])
w.writerow(['strict_gain_groups',len(rows),'','','',sum(r[-1]>r[-2] for r in rows)])
