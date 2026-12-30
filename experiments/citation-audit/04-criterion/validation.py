import csv,numpy as np
from pathlib import Path
def rows(f):return list(csv.DictReader(open(f+'.csv')))
checks=rows('results')
assert len(checks)==24*3*(2+6*3)
assert len({(r['batch'],r['roots'],r['method']) for r in checks})==len(checks)
assert len(rows('bank'))==24*12*3
assert len(rows('persistent'))==132
assert sum(int(r['changed']) for r in rows('persistent'))==94
for name in ('sky','tree','ocean'):
 d=Path('roles')/name
 past=np.load(d/'past.npz')
 new=np.load(d/'new.npz')
 keys=lambda a:[np.packbits(x).tobytes() for x in a]
 x=keys(past['rep'][8]);y=keys(new['rep'])
 assert len(set(x))==300 and set(x)==set(y)
 assert (x==y)==(name!='tree')
 print(name, 'paired rows recoverable', len(set(x)&set(y)))
 if name!='tree':
  streak=(past['pred']<.5).all(0)&new['rep'].all(1)
  print('residual',np.sum((new['pred']<.5)&streak))
for b in (range(24) if Path("cache").is_dir() else []):
 d=np.load('cache/%02d.npz'%b)
 assert np.allclose(d['post'].sum(-1),1,atol=1e-5)
 assert d['pr'].shape==(96,12,120)
 assert np.array_equal(d['n'],np.repeat([0,1,2],60))
 for r in checks:
  if int(r['batch'])==b and r['method']=='original':
   assert int(r['index'])==((d['pr']-d['cy'][:,None,:])**2).mean((0,2)).argmin()
print('checked',len(checks),'rows')
