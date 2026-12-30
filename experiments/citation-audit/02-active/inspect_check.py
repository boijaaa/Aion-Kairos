import numpy as np,csv,ast
r=list(csv.DictReader(open('runs.csv')))
for b in ['6','12','24']:
 def data(m):
  a=[x for x in r if x['n']=='1' and x['budget']==b and x['method']==m]
  assert [int(x['seed']) for x in a]==list(range(300))
  return np.array([int(x['hit']) for x in a])
 for m in ['fixed','random','cited']:
  d=data('active')-data(m)
  print(b,m,d.sum(),np.quantile(np.random.default_rng(44).choice(d,(5000,300)).mean(1),[.025,.975]))
for x in r:
 h=ast.literal_eval(x['sequence'])
 assert len(h)==int(x['budget']) and max(h.count(i) for i in h)<=3
for b in ['6','12','24']:
 print('unvisited hits',b,sum(x['hit']=='1' and x['visited']=='0' for x in r if x['n']=='1' and x['method']=='active' and x['budget']==b))
