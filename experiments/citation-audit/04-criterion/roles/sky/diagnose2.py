import numpy as np
import bench,next,next2

def run():
    d=np.load('work.npz')
    H=d['H']
    z=np.load('new.npz')
    r=z['report']
    triple=z['rep'].all(1)
    miss=triple&(z['pred']<.5)
    ever=miss&(np.load('past.npz')['pred']<.5).all(0)
    print("issued, missing in issued, always missing in issued",sum(r>=0),miss[r>=0].sum(),ever[r>=0].sum())
    print("number of confirmations for most likely claim given report",np.bincount(z['rep'].sum(1)[np.arange(len(r)),z['post'][:,:120].argmax(-1)][r>=0]))
    for model in (next,next2):
        p,w=bench.run(model,[H,d['degree'],d['obs']],d['W'])
        j=model.choose(p,d['y'],w)
        print(model.__name__,j,(model.publish(w)[:,j]>=0).sum(),((p[:,j]-d['y'])**2).mean())
    rng=np.random.default_rng(389)
    for two in [False,True]:
        stats=np.zeros((3,3),int)
        for _ in range(12):
            a=rng.integers(48,size=len(H))
            a[rng.random(len(H))<.25]=120
            b=np.where((a<120)&two&(rng.random(len(H))<.5),rng.integers(48,size=len(H)),120)
            t=(H[np.arange(len(H)),a]!=H[np.arange(len(H)),b]).reshape(-1,1,30,4)
            sim=t^(rng.random((len(H),3,30,4))<.1)
            for i,model in enumerate((next,next2)):
                _,w=bench.run(model,[H,d['degree'],sim],d['W'][9:10])
                r=model.publish(w)[:,0]
                correct=((r==a//4)|(r==b//4))&(a!=b)
                stats[i]+=[correct.sum(),((r>=0)&~correct).sum(),(r<0).sum()]
                if i==1:
                    r=next.publish(w)[:,0]
                    correct=((r==a//4)|(r==b//4))&(a!=b)
                    stats[2]+=[correct.sum(),((r>=0)&~correct).sum(),(r<0).sum()]
        print(two,stats)
if __name__=='__main__': run()
