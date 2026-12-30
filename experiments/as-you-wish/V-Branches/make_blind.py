from pathlib import Path
import random,csv,re
docs={}
for branch in 'ABC':
 raw=Path(branch,'log.md').read_text()
 xs=re.split(r'^##\s*([1-9])(?=\D|$)',raw,flags=re.M)
 assert xs[1::2]==list('123456789'),(branch,xs[1::2])
 for i,chunk in zip(xs[1::2],xs[2::2]):
  docs[branch+i]=chunk.split('\n##')[0].strip()
for s in [1,2]:
 randomizer=random.Random(732207+s)
 keys=list(docs)
 randomizer.shuffle(keys)
 with open(f'map{s}.csv','w') as f,open(f'blind{s}.md','w') as doc:
  w=csv.writer(f);w.writerow(['item','trial'])
  for j,k in enumerate(keys,1):
   w.writerow([j,k])
   body=docs[k]
   body=re.sub(r'\b\d{2}\.(?:csv|py)\b','記録ファイル',body)
   body=re.sub(r'第[1-9１-９]回','当該回',body)
   print('##',j,'\n',body,'\n',file=doc)
