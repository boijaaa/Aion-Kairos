if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv,statistics
from collections import defaultdict
D=defaultdict(list)
for r in csv.DictReader(open('episodes.csv')):
    q=list(map(int,r['queries'].split(',')))
    assert len(set(q))==len(q)==16
    D[r['mode'],int(r['reopen']),r['reverse']].append(r)
assert len(D)==40 and all(list(map(lambda r:int(r['id']),rows))==list(range(480)) for rows in D.values())
with open('summary.csv','w',newline='') as out:
    w=csv.writer(out)
    w.writerow('mode reopen reverse first_pct second_pct final_pct exact win_vs_no_reopen tie loss mean_inferred mean_cross1 mean_cross2 mean_cross3'.split())
    for (m,k,b),rows in D.items():
        def mean(field):return statistics.mean(int(r[field]) for r in rows)
        dif=[int(r['final'])-int(s['final']) for r,s in zip(rows,D[m,-1,b])]
        v=[m,k,b,*[round(mean(f)*100/32,3) for f in ('first','second','final')],sum(r['final']=='32' for r in rows),sum(x>0 for x in dif),dif.count(0),sum(x<0 for x in dif),*[round(mean(f),3) for f in ('inferred','cross1','cross2','cross3')]]
        w.writerow(v)
        if m=='learn' or (b=='True' and k==-2):print(v)
