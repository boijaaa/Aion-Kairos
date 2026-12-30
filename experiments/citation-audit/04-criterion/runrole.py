from evaluate import *
def role(b,name,code,bank_rows):
 d=dict(np.load('cache/%02d.npz'%b))
 W,pr,post,cy=[d[k] for k in ('W','pr','post','cy')]
 rows=[]
 def add(label,j):
  assert j in range(12)
  rows.extend(dict(row,method=label) for row in bank_rows if int(row['batch'])==b and int(row['index'])==j)
 if name=='baseline':
  add('original',lab.choose(pr,cy,post))
  add('keep8',0)
  return rows
 j=code.choose(pr.copy(),cy.copy(),post.copy())
 add(name+'-choice',j)
 vals,probs=bench.run(code,(d['H'],d['deg'],d['obs']),W)
 ref=lab.choose(vals,cy,probs)
 j=code.choose(vals,cy,probs)
 assert j in range(12)
 seen={}
 for suffix,k in [('all',j),('oldrule',ref)]:
  if k not in seen:
   pp,ww=bench.run(code,(d['th'],d['td'],d['to']),W[[k]])
   seen[k]=score(b,name+'-'+suffix,k,np.asarray(pp[:,0]),np.asarray(code.publish(ww)[:,0]),d['y'],d['truth'],d['n'],d['mask'])
  rows+=[dict(x,method=name+'-'+suffix) for x in seen[k]]
 return rows
def one(name):
 r=name.split('_')[0]
 if r=='baseline':code=None
 else:
  spec=importlib.util.spec_from_file_location(name,Path('roles')/r/('next2.py' if '_' in name else 'next.py'))
  code=importlib.util.module_from_spec(spec);sys.path.insert(0,str(Path('roles')/r));spec.loader.exec_module(code)
 bank_rows=list(csv.DictReader(open('bank.csv')))
 rows=[]
 for b in range(24):
  rows+=role(b,name,code,bank_rows)
  if b%6==0:print(name,b,flush=True)
 write('part_'+name+'.csv',rows)
if __name__=='__main__':one(sys.argv[1])
