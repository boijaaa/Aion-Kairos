import sys
from pathlib import Path
import csv
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent/'start'))
from hypotheses import X, T, DN, KEYS, LEGAL, F, prior_self, self_moves, np
labels=('random','help','hinder')
def write(n,cols,rows):
    with open(f'{n:02d}.csv','w',newline='') as out:
        w=csv.writer(out)
        w.writerow(cols.split())
        w.writerows(rows)
def moves(w):
    return np.array([self_moves(prior_self(T[w],KEYS[k])) for k in LEGAL[w]])
def evaluate(w,steps=5):
    a=moves(w)
    v=np.broadcast_to(T[w],a.shape)
    for _ in range(steps):
        response=np.column_stack([v[:,d].min(1) for d in DN])
        v=np.take_along_axis(response,a,1)
    return v.T
def conditional(w):
    v=evaluate(w)
    s=np.stack([np.ones_like(v),v,1-v])
    m=(s==s.max(axis=2,keepdims=True))
    return m/m.sum(axis=2,keepdims=True)
def get_prob():
    p=np.zeros((3,16,len(KEYS)))
    for w,ids in enumerate(LEGAL):
        p[:,:,ids]+=conditional(w)/len(T)
    assert np.allclose(p.sum(2),1)
    return p
