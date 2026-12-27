if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

from bits import *
c=(False,False)
xs=[transcript(j,c) for j in ids]
with open('parity.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['mask','correct','perfect'])
 for m in range(1,64):
    groups=[0,0]
    for j,x in enumerate(xs):groups[(x&m).bit_count()%2]|=1<<j
    d={}
    for s in groups:d.update(tree(s,c,True))
    w.writerow([format(m,'06b')[::-1],sum(d.values()),list(d.values()).count(32)])
    if min(d.values())==32:print('xor',m)
for r in list(csv.reader(open('scores.csv')))[1:]:
 assert sum(map(int,r[7:]))==int(r[4])
 if r[0]=='own' and r[1]=='True' and r[2]=='2' and r[5]=='480':print(r[3])
# Replay individual trials with lists instead of bit sets.
def ask(pool,a,seen):
 def priority(q):
    n=sum(R[h][q] for h in pool)
    return (abs(2*n-len(pool)),q)
 return min((q for q in range(a*16,a*16+16) if q not in seen),key=priority)
def play_list(j,pool,seq):
 seen=[];answers=[]
 for a in seq:
    q=ask(pool,a,seen);seen.append(q)
    v=R[j][q];answers.append(v)
    pool=[h for h in pool if R[h][q]==v]
 return answers,pool
for j in ids:
 answers,_=play_list(j,list(ids),[0,1]*3)
 assert sum(v<<i for i,v in enumerate(answers))==xs[j]
for mask in (41,60,61):
 groups=[[],[]]
 for j,x in enumerate(xs):groups[(x&mask).bit_count()%2].append(j)
 for pool in groups:
    for j in pool:
        _,left=play_list(j,pool,[1,0]*3+[0,1]*2)
        assert all(R[h][:32]==R[j][:32] for h in left)
 print('verified',mask,list(map(len,groups)))
