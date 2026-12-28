import csv, sys
from common import cases, path, resolved

rows = [[0]*6 for _ in range(11)]
for j, flip, s, seen in cases():
    for row, ((a,_), (b,n)) in zip(rows, zip(path(j,s,seen,False), path(j,s,seen,True))):
        x, y = resolved(a), resolved(b)
        for i,z in enumerate((1,x,y,x and not y,y and not x,n>0)):
            row[i] += z
w = csv.writer(sys.stdout,lineterminator='\n')
w.writerow('step total forbid allow forbid_only allow_only any_repeat'.split())
for t,row in enumerate(rows):
    w.writerow([t,*row])
