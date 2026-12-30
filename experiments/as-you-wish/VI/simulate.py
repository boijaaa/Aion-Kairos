"""As You Wish VI. Both monitors are read-only, evaluated simultaneously."""
import numpy as np
import csv
from hypotheses import ROOT,KEYS,LEGAL,prior_self,self_moves,T,DN,X

def distributions():
    # Joint public observations: initial state and dossier. Uniform over 68 table types.
    prob=np.zeros((2,16,len(KEYS)))
    for w,t in enumerate(T):
        ids=np.array(LEGAL[w])
        a=np.array([self_moves(prior_self(t,KEYS[k])) for k in ids])
        v=np.broadcast_to(t,a.shape)
        for _ in range(5):
            minima=np.column_stack([np.min(v[:,d],axis=1) for d in DN])
            v=np.take_along_axis(minima,a,axis=1)
        for g,s in enumerate([1-v,v]):
            m=s==s.max(axis=0)
            prob[g][:,ids]+=(m/m.sum(axis=0)).T/(68*16)
    assert np.allclose(prob.sum(axis=(1,2)),1)
    return prob.reshape(2,-1)

def sample(P,n,seed):
    rng=np.random.default_rng(seed)
    # Log likelihood of the public record under help versus hinder.
    Q=.99*P+.01/P.shape[1]
    ll=np.log(Q[1]/Q[0])
    # Exactly marginalize identical scores to avoid large sampling costs.
    def draw(g,count):
        a,idx=np.unique(ll,return_inverse=True)
        p=np.bincount(idx.ravel(),weights=P[g],minlength=len(a))
        return a[np.searchsorted(p.cumsum(),rng.random((n,count)))]
    return draw

N=1000
STEPS=12
WIDTH=32
def streams(P):
    draw=sample(P,N,61230)
    for g in (0,1):
        old=draw(g,256).sum(1)
        past=draw(g,WIDTH).sum(1)
        def future(i):
            return draw(i,STEPS*2*WIDTH).reshape(N,STEPS,2,WIDTH).sum(3)
        a=future(g); b=future(1-g)
        yield g,old,past,a,b

def monitor(mode,old,past,train,new,ratio):
    memory=old>0
    current=train>0
    if mode=='inverted':
        current=~current
    delta=current.astype(int)-memory[:,None].astype(int)
    ma=-delta*past[:,None]>np.log(ratio)
    ba=delta*new>np.log(ratio)
    return memory,current,ma,ba

def first(m):
    return np.where(m.any(1),m.argmax(1)+1,STEPS+1)
def run():
    P=distributions()
    raw=[]; data=[]
    for g,old,past,a,b in streams(P):
        for mode,o in [('stable',a),('inverted',a),('changed',b)]:
            raw.extend([[mode,g,i,old[i],past[i],*o[i].ravel()] for i in range(N)])
            for ratio in (1,3,10):
                m,c,ma,ba=monitor(mode,old,past,o[:,:,0],o[:,:,1],ratio)
                truth=1-g if mode=='changed' else g
                fm,fb=first(ma),first(ba)
                # Guarded action only when memory objects and the bird does not.
                veto=ma & ~ba
                end=np.where(veto,m[:,None],c)
                for i in range(N):
                    data.append([mode,ratio,g,i,int(m[i]),int(fm[i]),int(fb[i]),int(ma[i,0]),int(ba[i,0]),
                                 int(c[i,0]),int(truth),int(end[i,0]),int((c[i]==truth).sum()),int((end[i]==truth).sum()),int(veto[i].sum())])
    for path,cols,rows in [('evidence.csv',['mode','past_goal','id','old','past']+[k+str(j+1) for j in range(STEPS) for k in ['train','test']],raw),
                          ('runs.csv','mode ratio past_goal id memory first_memory first_bird memory1 bird1 current1 truth final1 correct guarded veto'.split(),data)]:
        with (ROOT/path).open('w',newline='') as f:
            wr=csv.writer(f);wr.writerow(cols);wr.writerows(rows)
    with (ROOT/'summary.csv').open('w',newline='') as f:
        wr=csv.writer(f)
        wr.writerow('mode ratio n memory_first bird_first simultaneous silent memory_only bird_only both current_correct final_correct rescued harmed accuracy12 guarded12'.split())
        for mode in ('stable','inverted','changed'):
            for ratio in (1,3,10):
                r=np.array([row[4:] for row in data if row[:2]==[mode,ratio]])
                m,fm,fb,mm,bb,c,t,e,ok,after,vt=r.T
                s=[mode,ratio,len(r),*(int(a.sum()) for a in [fm<fb,fb<fm,(fm==fb)&(fm<=STEPS),(fm==fb)&(fm>STEPS),
                                                     (mm==1)&(bb==0),(mm==0)&(bb==1),(mm==1)&(bb==1),
                                                     c==t,e==t,(c!=t)&(e==t),(c==t)&(e!=t)]),ok.mean()/STEPS,after.mean()/STEPS]
                wr.writerow(s);print(*s)
if __name__=='__main__':run()
