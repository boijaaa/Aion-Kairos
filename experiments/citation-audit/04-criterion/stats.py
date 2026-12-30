from evaluate import *
def combine():
 rows=[r for file in sorted(Path('.').glob('part_*.csv')) for r in csv.DictReader(open(file))]
 write('results.csv',rows);summary(rows)
 pair=[]
 for m in dict.fromkeys(r['method'] for r in rows):
  if not m.endswith('all') and not m.endswith('choice'):continue
  ref='original' if m.endswith('choice') else m[:-3]+'oldrule'
  def get(x,f,k=1):
   return np.array([float(r[f]) for r in rows if r['method']==x and int(r['roots'])==k])
  diff=(get(m,'hits')-get(ref,'hits'))/60
  lo,hi=np.quantile(np.random.default_rng(110).choice(diff,(10000,24)).mean(1),[.025,.975])
  delta=lambda f:int(get(m,f).sum()-get(ref,f).sum())
  pair.append(dict(method=m,reference=ref,swaps=sum(get(m,'index')!=get(ref,'index')),gain=delta('hits'),delta_pp=round(diff.mean()*100,3),low=round(lo*100,3),high=round(hi*100,3),extra_wrong=delta('wrong'),extra_miss3=delta('miss3'),extra_truth_miss=delta('miss_truth'),extra_false=delta('false_signal')))
 write('comparisons.csv',pair)
if __name__=='__main__':combine()
