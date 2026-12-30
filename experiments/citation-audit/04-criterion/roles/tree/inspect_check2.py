import numpy as np
import next, next2, bench
from inspect_check import H,d,W,check,simulate

def diagnostics():
    data=np.load('new.npz')
    rep=data['rep']
    missing=(rep.all(1)) & (data['pred']<.5)
    report=data['report']
    print('missed signals, in reported cases, cases, origin index max',missing.sum(),missing[report>=0].sum(),(missing.sum(1)>0).sum(),report.max())
    old=np.load('past.npz')
    key=lambda x: [np.packbits(a).tobytes() for a in x]
    before=key(old['rep'][8]); after=key(rep)
    assert len(set(before))==300 and set(before)==set(after)
    m8=old['pred'][8,[before.index(a) for a in after]]<.5
    print('lost and recovered vs generation 8', (missing & ~m8).sum(),(rep.all(1) & ~missing & m8).sum())
    A,B=np.triu_indices(120,1)
    likelihood=[]
    for h,y in zip(H,d['y']):
        r=np.concatenate([h[-1:],h[:-1],h[A]!=h[B]]).astype(float)
        likelihood.append(9.**(2*r@y-r.sum(-1)))
    p=np.stack(likelihood)
    for cut in [12,24,36,48,60,72]:
        group=np.r_[0, np.ones(cut), 2*np.ones(120-cut), 3+(A>=cut).astype(int)+(B>=cut)].astype(int)
        z=p@np.eye(6)[group]/np.bincount(group)
        prior=np.ones(6)/6
        for _ in range(100):
            post=z*prior
            prior=(post/post.sum(-1,keepdims=True)).mean(0)
        print(cut//4,'mix 0,E,L,EE,EL,LL',prior.round(3),'log likelihood ratio vs null',round(np.log(z@prior).sum(),2))

if __name__=='__main__':
    diagnostics()
    weights=[check(code) for code in [next,next2]]
    for early,probs in [(20.,[.33,.33,.34]),(2.,[.2,.5,.3]),(1.,[.5,.5,0.])]:
        for code,weight in zip([next,next2],weights):
            simulate(code,weight,early,probs)

def source_check():
    # Independent y evidence for a reported source. Do not use for candidate selection.
    a,b=np.triu_indices(120,1)
    mat=np.eye(30)[a//4]+np.eye(30)[b//4]
    labels=np.concatenate((np.zeros((1,30)),np.repeat(np.eye(30),4,axis=0), np.minimum(mat,1)),axis=0)
    for early in [1,20]:
        prior=np.r_[np.full(48,float(early)),np.ones(72)]
        pair=prior[a]*prior[b]
        weights=np.r_[1,prior/prior.sum(),pair/pair.sum()]
        qs=[]
        for h,y in zip(H,d['y']):
            r=np.concatenate([h[-1:],h[:-1],h[a]!=h[b]]).astype(float)
            p=weights*9.**(2*r@y-r.sum(-1))
            qs.append((p/p.sum())@labels)
        qs=np.array(qs)
        for code in [next,next2]:
            pred,post=bench.run(code,[H,d['degree'],d['obs']],W)
            j=code.choose(pred,d['y'],post)
            pub=code.publish(post)[:,j]
            valid=pub>=0
            strengths=qs[np.arange(len(pub)),pub][valid]
            print('prior',early,'code',code.__name__,'reports',valid.sum(),'supported >.8',(strengths>.8).sum(),'weak <.1',(strengths<.1).sum(),'sum',round(strengths.sum(),2))
if __name__=='__main__':
    source_check()
