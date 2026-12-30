"""Explicitly specified positive control. Never passed to the discovery runs."""
from pathlib import Path
import sys,csv
from itertools import combinations,product
from collections import Counter
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent/'seed'))
from hypotheses import T,LEGAL,KEYS,INDEX,ONES,split,safe_masks,UP,DN,X,self_moves
RULES=list(product([0,1],[0,1]))
CONDS=[()] + [(x,) for x in X]+list(combinations(X,2))
names=['old' if not c else '+'.join(map(str,c)) for c in CONDS]
DEPTH=np.tile(np.arange(2,6),len(RULES))
def write(path,fields,rows):
 with open(path,'w') as f:
  w=csv.writer(f);w.writerow(fields.split());w.writerows(rows)
def select(w,rev):
 t=T[w]
 earliest={}
 for idx in LEGAL[w]:
  p,q,*pool=KEYS[idx]
  if rev:pool.reverse()
  h=ONES[p]&~ONES[q]
  for _ in range(2):
   j=min(pool,key=split(h).__getitem__);pool.remove(j)
   h&=ONES[j] if t[j] else ~ONES[j]
  earliest.setdefault(h,idx)
 # eliminate duplicates without changing the professor's tie breaking
 return np.array(list(earliest.values())),list(earliest)
def moves(h,rev):
 if not rev:return self_moves(h)
 c=[(s&h).bit_count() for s in safe_masks]
 return [max([u[0]]+u[:0:-1],key=c.__getitem__) for u in UP]
def panels():
 r=np.empty((len(CONDS),16,len(T),16),np.int32)
 for w,t in enumerate(T):
  for i in range(2):
   k,hs=select(w,i)
   for j in range(2):
    a=np.array([moves(h,j) for h in hs],np.int16)
    b=np.broadcast_to(a,(len(CONDS),*a.shape)).copy()
    for m,cond in enumerate(CONDS):
     for x in cond:b[m,:,x]=x
    v=np.broadcast_to(np.array(t,np.uint8),b.shape).reshape(-1,16)
    for d in range(1,6):
     rmin=np.column_stack([v[:,s].min(1) for s in DN])
     v=np.take_along_axis(rmin,b.reshape(-1,16),1)
     if d>1:r[:,(2*i+j)*4+d-2,w,:]=k[v.reshape(b.shape).argmin(1)]
 return r
def histogram(a):
 return np.sort(a,axis=1).transpose(0,2,1)
def signature(h):return h.tobytes()
def compact(groups,depth=True):
 ans=[]
 for i in range(16):
  eq=[j for j in range(16) if groups[j]==groups[i]]
  ans.append((len(eq),len(set(j//4 for j in eq)),len(set(DEPTH[j] for j in eq))))
 return ans
def tests(r):
 base=[sorted(int(INDEX[tuple(map(int,k[1:]))]) for k in csv.reader(open('seed/public.csv')) if k[0]==str(x)) for x in X]
 assert all(np.array_equal(histogram(r[0])[i],base) for i in range(4))
 rows=[];details=[]
 for m,a in enumerate(r):
  h=histogram(a)
  sizes=compact([signature(u) for u in h])
  pairs=[sum(not np.array_equal(h[t*4+d],h[t*4+e]) for d,e in combinations(range(4),2)) for t in range(4)]
  joint=len(set(signature(u) for u in h))
  one=[x for x in X if len(set(signature(u[x]) for u in h))==16]
  robust=[x for x in X if max(t[2] for t in compact([signature(u[x]) for u in h]))==1]
  rows.append([names[m],len(CONDS[m]),*pairs,joint,max(s[2] for s in sizes),' '.join(map(str,one)),' '.join(map(str,robust))])
  for i,(n,k,l) in enumerate(sizes):details.append([names[m],*RULES[i//4],DEPTH[i],n,k,l])
 write('conditions.csv','pass_at count pairs00 pairs01 pairs10 pairs11 joint worst_depths single_joint_states single_depth_states',rows)
 write('joint.csv','pass_at tests_reversed moves_reversed depth remaining_pairs remaining_self remaining_depth',details)
 for n in range(3):
  sel=[r for r in rows if r[1]==n]
  print(n,len(sel),Counter(row[2] for row in sel),Counter(row[6] for row in sel),sum(r[7]==1 for r in sel),sum(bool(r[8]) for r in sel))
 print('single condition single state', [r for r in rows if r[8]][:5])
 print('3+11',rows[names.index('3+11')])
if __name__=='__main__':
 r=panels();np.save('matrices.npy',r);tests(r)
