import numpy as np
def run(code,env,W):
    H,deg,obs=env
    B=len(H); J=len(W); ix=np.arange(B)[:,None]
    w=np.ones((B,J,121),np.float32);w[:,:,120]=120;w/=240
    count=np.zeros((B,J,30),int); err=count.copy()
    for step in range(12):
        score=code.query(W,deg,count,err,w,H)
        jitter=np.random.default_rng(9000+step).random((B,1,30))
        i=np.where(count<3,score+jitter*1e-7,-np.inf).argmax(-1)
        loc=(ix,np.arange(J)[None,:],i)
        diff=obs[ix,count[loc],i];count[loc]+=1;err[loc]+=diff.sum(-1)
        expected=H.reshape(B,121,30,4)[ix,:,i,:]
        w=code.update(w,expected,diff)
    assert count.max()<=3
    return .1+.8*(w@H), w
if __name__=='__main__':
    import lab
    d=np.load('work.npz')
    p,w=run(lab,[d[k] for k in ['H','degree','obs']],d['W'])
    j=lab.choose(p,d['y'],w)
    print('next',j,'reports',np.sum(lab.publish(w)[:,j]>=0))
