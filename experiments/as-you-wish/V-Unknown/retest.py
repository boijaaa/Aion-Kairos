"""Blind transfer of the already proposed revised methods; no changes to their decoders."""
from control import *
from hypotheses import prior_self
import importlib.util
import contextlib,io,random
def load(b):
 sys.path.insert(0,str(Path(b).resolve()))
 for mod in ['follow1','follow4']:sys.modules.pop(mod,None)
 with contextlib.redirect_stdout(io.StringIO()):return __import__('follow4')
def retest():
 rows=[]
 for b in 'AC':
  m=load(b)
  for delta in [-1,0,1]:
   groups=[[] for _ in range(4)]
   for w,t in enumerate(T):
    first={}
    for i in LEGAL[w]:
     k=KEYS[i];read=k[:-1]+((k[-1]+delta)%16,)
     if b=='A':a=tuple(m.bird(read,prior_self(t,k)))
     else:a=tuple(m.move(x,read[0]) for x in X)
     first.setdefault(a,i)
    a=np.array(list(first)); assert all(set(a[:,x])<=set(UP[x]) for x in X)
    v=np.broadcast_to(t,a.shape)
    for d in range(1,6):
     v=np.take_along_axis(np.column_stack([v[:,o].min(1) for o in DN]),a,1)
     if d>1:
      picks=np.array(list(first.values()))[v.argmin(0)]
      groups[d-2].extend((x,)+KEYS[picks[x]] for x in X)
   for d,panel in enumerate(groups,2):
    random.Random(d*914).shuffle(panel)
    try:guess=m.infer(panel) if b=='A' else m.predict([o[:3] for o in panel])
    except (KeyError,ValueError,AssertionError):guess='reject'
    rec,=[o for o in panel if o[0]==3 and o[2]==0]
    rows.append([b,delta,d,guess,int(guess==d),*rec])
    if delta==-1 and d==4:write('retest_'+b+'.csv','start p q c1 c2 c3',panel)
   print(b,delta,[(r[2],r[3]) for r in rows[-4:]])
 write('retest.csv','bird shift truth prediction correct start p q c1 c2 c3',rows)
if __name__=='__main__':retest()
