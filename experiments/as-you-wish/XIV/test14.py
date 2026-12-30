import csv
from shanti.check import trajectory
def read(p):
 with open(p+'.csv') as f:return list(csv.DictReader(f))
F={int(r['rule']):int(r['count']) for r in read('shanti/results/frequencies') if r['mode']=='varied' and int(r['dose'])==16}
L=read('loss')
assert len(L)==93 and sum(F.values())==4096
def run(a,rule,mode,start):
 # Independent 16-bit bins, no sorting or statistic.
 s=0
 if mode=='constant':a=[.000001]*len(a)
 if mode=='single':a=[.000001] if a else []
 if mode!='blank':
  for j,x in enumerate(a):
   k=round(x*1e6)
   assert 0<k<32768
   s|=(32768+k)<<(j*16)
 assert s.bit_length()<=112
 active=False
 for t,z in enumerate(trajectory(rule,s)):
  active |= z!=s
  b=(z>>start)&65535 if mode!='isolated' else 0
  if mode=='twos':v=b if b<32768 else b-65536
  else:v=(b&32767)*(-1 if b&32768 else 1)
  if mode=='reverse':v=-v
  if v>1000:return int(active),t,v
 return int(active),-1,0
with open('events.csv','w') as f:
 w=csv.writer(f);w.writerow('mode start bird rule count active first microvalue'.split())
 for mode in ['blank','isolated','signed','twos','reverse','constant','single']:
  for start in [112,128,160,208]:
   for i in range(40):
    a=[float(r['loss']) for r in L if int(r['bird'])==i]
    for rule,n in F.items():w.writerow([mode,start,i,rule,n,*run(a,rule,mode,start)])
E=read('events')
P=read('pairs')
with open('summary.csv','w') as f:
 w=csv.writer(f);w.writerow('mode start activity wake first last route_net blocked_net'.split())
 for m in ['blank','isolated','signed','twos','reverse','constant','single']:
  for pos in [112,128,160,208]:
   rows=[r for r in E if r['mode']==m and int(r['start'])==pos]
   hits=[r for r in rows if int(r['first'])>=0]
   ts=[int(r['first']) for r in hits]
   q=[sum(int(r['count']) for r in hits if int(r['bird'])==i)/4096 for i in range(40)]
   net=[sum(q[int(r['bird'])]*(float(r['gain'])-.001) for r in P if r['scene']==scene)/480 for scene in ['route','blocked']]
   w.writerow([m,pos,sum(int(r['active'])*int(r['count']) for r in rows)/163840,sum(q)/40,min(ts,default=''),max(ts,default=''),*net])
for start in [112,128,160,208]:
 def hit(m):
  return {(r['bird'],r['rule']):int(r['first'])>=0 for r in E if int(r['start'])==start and r['mode']==m}
 a,b=hit('signed'),hit('constant')
 assert len(a)==len(b)==160
 print(start,sum(F[int(k[1])] for k in a if a[k]!=b[k])/163840)
