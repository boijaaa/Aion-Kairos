from pathlib import Path
import csv,statistics
def rows(name):
 with open(name) as f:return list(csv.DictReader(f))
labels={}
for n in [0,1,2]:
 key={r["item"]:r['trial'] for r in rows(f'map{n}.csv')} if n else {b+str(i):b+str(i) for b in 'ABC' for i in range(1,10)}
 labels[n]={key[r['item']]:r['label'] for r in rows(f'rate{n}.csv')}
 assert len(rows(f'rate{n}.csv'))==len(labels[n])==27 and set(labels[n].values())<=set("EIBR")
scores={}
with open("scores.csv","w") as f:
 w=csv.writer(f)
 w.writerow('trial parent judge1 judge2 majority internal broad reversal'.split())
 for k in sorted(labels[0]):
  a=''.join(labels[n][k] for n in [0,1,2])
  def yes(c):return int(sum(x in c for x in a)>=2)
  scores[k]=[yes('IR'),yes('BIR'),yes('R')]
  l=next((t for t in 'RIBE' if a.count(t)>=2),'B')
  if scores[k][0]:l='R' if scores[k][2] else 'I'
  w.writerow([k,*a,l,*scores[k]])
  print(k,a,l)
print('branch | first I | first B or I | first R')
for b in 'ABC':
 print(b,*(next((j for j in range(1,10) if scores[b+str(j)][c]),'>9') for c in range(3)))
for n in range(3):
 print('reader',n,*(next((j for j in range(1,10) if labels[n][b+str(j)] in 'IR'),'>9') for b in 'ABC'))
print('unanimous',sum(len({labels[n][k] for n in range(3)})==1 for k in scores))
