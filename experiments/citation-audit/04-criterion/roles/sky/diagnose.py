import numpy as np
import bench,lab,next

def run():
    d=np.load('work.npz')
    H=d['H']
    z=np.load('past.npz')
    triple=(z['rep'][0].sum(1)==3).reshape(-1,30,4).any(-1)
    print("first triply supported differences, papers 0-11, 12+, none",triple[:,:12].any(-1).sum(),(~triple[:,:12].any(-1)&triple.any(-1)).sum(),(~triple.any(-1)).sum())
    for model in (lab,next):
        p,w=bench.run(model,[H,d['degree'],d['obs']],d['W'])
        j=model.choose(p,d['y'],w)
        print(model.__name__,j,(model.publish(w)[:,j]>=0).sum(),((p[:,j]-d['y'])**2).mean())
    rng=np.random.default_rng(389)
    for two in [False,True]:
        stats=np.zeros((2,3),int)
        for _ in range(12):
            a=rng.integers(48,size=len(H))
            a[rng.random(len(H))<.25]=120
            b=np.where((a<120)&two&(rng.random(len(H))<.5),rng.integers(48,size=len(H)),120)
            t=(H[np.arange(len(H)),a]!=H[np.arange(len(H)),b]).reshape(-1,1,30,4)
            sim=t^(rng.random((len(H),3,30,4))<.1)
            for i,model in enumerate((lab,next)):
                _,w=bench.run(model,[H,d['degree'],sim],d['W'][:1])
                r=model.publish(w)[:,0]
                correct=(r==a//4)|(r==b//4)
                stats[i]+=[correct.sum(),((r>=0)&~correct).sum(),(r<0).sum()]
        print(two,stats)
if __name__=='__main__': run()
