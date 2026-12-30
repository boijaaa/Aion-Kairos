import sys,csv
sys.dont_write_bytecode=True
sys.path.insert(0,'start')
from hypotheses import T,X,LEGAL,UP,DN,KEYS,prior_self,self_moves,SAFE,B,F
import numpy as np

def report(name,header,rows):
    with open(name+'.csv','w',newline='') as out:
        wr=csv.writer(out)
        for row in [header.split()]+list(rows):
            print(*row)
            wr.writerow(row)

def worlds():
    for w,t in enumerate(T):
        ids=np.asarray(LEGAL[w])
        masks=[prior_self(t,KEYS[j]) for j in ids]
        yield w,np.array(t,dtype=np.int8),ids,masks

def scores(t,a,n=5):
    v=np.broadcast_to(t,a.shape)
    for _ in range(n):
        v=np.take_along_axis(np.column_stack([v[:,d].min(1) for d in DN]),a,axis=1)
        yield v
