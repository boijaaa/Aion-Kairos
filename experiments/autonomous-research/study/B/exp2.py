import csv, sys
from common import cases, path, resolved
from circuit import Q, R, balance, keep

def tie(j,s,seen,pref):
    used = set()
    for t in range(5):
        avail = (q for q in Q if q//16 == t%2 and q not in used)
        q = max(avail, key=lambda q: (balance(s,q), (q in seen)==pref, -q))
        used.add(q)
        s = keep(s,q,R[j][q])
        assert (s >> j) & 1
    return resolved(s)

names = ['number','fresh','repeat']
rows = [[0]*6 for _ in names]
for j, flip, s, seen in cases():
    f, n = (resolved(list(path(j,s,seen,allow,5))[-1][0]) for allow in (False,True))
    for row,z in zip(rows,[n,tie(j,s,seen,False),tie(j,s,seen,True)]):
        for i,v in enumerate((1,z,f and not z,f and not n and z,z and not n,n and not z)):
            row[i] += v
w = csv.writer(sys.stdout,lineterminator='\n')
w.writerow('tie total solved forbid_only rescued_from_147 gains_vs_number losses_vs_number'.split())
for name,row in zip(names,rows):
    w.writerow([name,*row])
