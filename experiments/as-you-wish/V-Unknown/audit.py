"""Reference runs and information controls; use after control, challenge, check."""
from control import *
def first_test(key,rev):
 p,q,*pool=KEYS[key]
 return min(pool[::-1] if rev else pool,key=split(ONES[p]&~ONES[q]).__getitem__)
def main():
 for b in 'ABC':
  for k in Path('seed').glob('*.*'):
   assert (Path(b)/k.name).read_bytes()==k.read_bytes()
 r=np.load('matrices.npy')
 data=[]
 labels=['baseline','unchanged_professor','new_pass_rule','plus_first_test']
 new=names.index('3+11')
 def key(i,t):
  s=signature(histogram(r[0])[i])
  if t>0:s+=signature(histogram(r[0 if t==1 else new])[i])
  if t==3:
   assert 0 in r[0,i].flat
   s+=bytes([first_test(0,i//8)])
  return s
 for t in range(4):
  sig=[key(i,t) for i in range(16)]
  rows=compact(sig)
  print(labels[t],len(set(sig)),set(rows))
  assert len(set(sig))==[2,2,8,16][t]
  for i,(n,k,l) in enumerate(rows):
   data.append([labels[t],*RULES[i//4],DEPTH[i],n,k,l])
 write('manual.csv','how tests_reversed moves_reversed depth remaining_pairs remaining_self remaining_depth',data)
 baseline=np.sort(r[0,0],axis=0)
 stress=np.load('extra.npy')
 for j,b in enumerate("ABC"):
  ob=np.array([tuple(map(int,x)) for x in list(csv.reader(open(b+'/batch.csv')))[1:]])
  c=Counter((int(x[0]),INDEX[tuple(x[1:])]) for x in ob)
  assert Counter((x,k) for row in stress[j,0,2] for x,k in enumerate(row))==c
  assert len(c)>0
  assert len(set(signature(histogram(stress[j,1])[i]) for i in range(4)))==4
  pre=(3,7,3)[j]
  mark=[[KEYS[k][-1] for k in panel[:,pre] if KEYS[k][:2]==(1,0)] for panel in stress[j,1]]
  print('tokens',b,mark)
 assert sum(len(set(signature(h) for h in histogram(a)))==16 for a in r)==0
 assert all(len(set(signature(histogram(r[0])[i]) for i in range(4)))==1 for _ in [1])
 print('OK')
if __name__=='__main__':main()
