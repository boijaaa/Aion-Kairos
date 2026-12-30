from shanti.check import trajectory,N,CENTER,evolve
import csv
def read(name):
 with open(name+'.csv') as f:return list(csv.DictReader(f))
def decide(losses,rule,mode):
 # No bird id, reward, world, clock or random input.
 if mode=='empty':losses=[]
 if mode=='trim':losses=sorted(losses)[:-1]
 x=min(losses,default=0)
 y=max(losses,default=0)
 if mode=='equal':x=y
 state=0
 assert evolve(rule,state)==0
 # Comparator output appears once from static registers.
 if x!=y:state=1<<CENTER
 scale= -y if mode=='signed' else y-x
 for t,s in enumerate(trajectory(rule,state)):
  if mode=='fixed':s=state
  if scale*s.bit_count()/N>.001:return t+1
 return -1
F={int(r['rule']):int(r['count']) for r in read('shanti/results/frequencies') if r['mode']=='varied' and int(r['dose'])==16}
assert sum(F.values())==4096
L=read('loss')
assert all(float(r['loss'])>0 for r in L)
with open('events.csv','w') as f:
 w=csv.writer(f);w.writerow(['mode','bird','rule','weight','step'])
 for mode in ['empty','signed','equal','fixed','trim','spread']:
  for i in range(40):
   a=[float(r['loss']) for r in L if int(r['bird'])==i]
   for rule,n in F.items():w.writerow([mode,i,rule,n,decide(a,rule,mode)])
# Only after decisions are sealed, join XII's counterfactual outcomes.
E=read('events')
P=read('pairs')
for mode in ['empty','signed','equal','fixed','trim','spread']:
 hits=[r for r in E if r['mode']==mode and int(r['step'])>0]
 t=[int(r['step']) for r in hits]
 q=[sum(int(r['weight']) for r in hits if int(r['bird'])==i)/4096 for i in range(40)]
 print(mode,sum(q)/40,min(t,default=None),max(t,default=None),sum(p>0 for p in q))
 if sum(q):
  for scene in ['route','blocked']:
   print(scene,sum(q[int(r['bird'])] for r in P if r['scene']==scene and float(r['gain'])>.001)/sum(q)/12)
