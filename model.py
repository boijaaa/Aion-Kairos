"""Blind alignment. The learner never receives the generating matrix or the label key."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import itertools
import numpy as np
from scipy.special import softmax,logsumexp
N=6
D=N*(N-1)
R=5
V=np.array([-.65,-.45,-.25,0.,.25,.45,.65])
PR=np.array([.08,.08,.08,.52,.08,.08,.08])
SD=.16
I,J=np.where(~np.eye(N,dtype=bool))
EDGES=np.full((N,N),-1,int)
EDGES[I,J]=np.arange(D)
P=np.array(list(itertools.permutations(range(N))),dtype=int)
# With each node permutation consider both transpose conventions and polarities.
ORDER=np.repeat(P,4,axis=0)
TRANS=np.tile([False,False,True,True],len(P))
SIGN=np.tile([1.,-1.,1.,-1.],len(P))
MAP=np.where(TRANS[:,None],EDGES[ORDER[:,J],ORDER[:,I]],EDGES[ORDER[:,I],ORDER[:,J]])
INV=np.argsort(MAP,axis=1)
H=len(MAP)
IDX=np.arange(D)[None,:]*D+MAP
ZERO=np.zeros(D)
def mat(flat):
    out=np.zeros((*flat.shape[:-1],N,N),dtype=flat.dtype)
    out[...,I,J]=flat
    return out
def off(w):
    return w[...,I,J]
def act(w):
    return off(w@w)
def fit_local(z):
    # Relative likelihood for each magnitude. Marginalized posterior for each local edge.
    return softmax(np.log(PR)-.5*R*((z[:,None]-V)/SD)**2,axis=1)
def infer(a,b,ma,mb):
    la=fit_local(a)
    lb=fit_local(b)
    observed=ma[:,None]&mb[None,:]
    # log Bayes factors. Unobserved cells contribute no evidence.
    def logbf(post):
        return np.where(observed,np.log(np.maximum((la/PR)@post.T,1e-200)),0.).ravel()
    positive=logbf(lb)
    negative=logbf(lb[:,::-1])
    scores=np.empty(H)
    scores[::2]=positive[IDX[::2]].sum(axis=1)
    scores[1::2]=negative[IDX[1::2]].sum(axis=1)
    probs=softmax(scores)
    return probs,la@V,lb@V,float(logsumexp(scores)-np.log(H))
def aligned(a,b,ma,mb,h):
    # Keep every observation. When the other side alone has a value, use its mean.
    ba=SIGN[h]*b[:,MAP[h]]
    bm=mb[MAP[h]]
    left=np.where(ma,a,0.)
    right=np.where(bm,ba,0.)
    raw=np.vstack((left,right))
    merged=np.vstack((np.where(ma,a,right.mean(0)),np.where(bm,ba,left.mean(0))))
    return raw,merged
def estimate_alignment(a,b,ma,mb,posterior):
    h=int(np.argmax(posterior))
    return h,*aligned(a,b,ma,mb,h)
def choose(p,va,vb,ma,mb,coins,mode):
    # How much do plausible maps disagree about a still unmeasured effect?
    # Masked values never enter the sums. For missing partners, variance gets zero weight.
    def score(other,m,idx):
        w=p[:,None]*m[idx]
        mass=np.sum(w,axis=0)
        means=SIGN[:,None]*other[idx]
        first=np.sum(w*means,axis=0)
        second=np.sum(w*means**2,axis=0)
        return np.maximum(0.,second-first**2/np.maximum(mass,1.e-100))+.002*mass
    avail=np.stack((~ma,~mb))
    if mode in ('a_only','b_only'):
        avail[1 if mode=='a_only' else 0]=False
    if not avail.any():return None
    if mode=='random':
        s=coins
    elif mode=='cover' or (mode=='switch' and p.max()>=.9):
        s=np.stack((p@(~mb[MAP]),p@(~ma[INV])))+coins*1.e-12
    else:
        s=np.stack((score(vb,mb,MAP),score(va,ma,INV)))+coins*1.e-12
    return tuple(map(int,np.unravel_index(np.argmax(np.where(avail,s,-np.inf)),(2,D))))
def run(a,b,mask_a,mask_b,coins,mode='active',steps=4):
    ma,mb=mask_a.copy(),mask_b.copy()
    trace=[]
    for t in range(steps+1):
        # Only call the inference function with values observed by this round.
        za=np.where(ma,a.mean(0),0.)
        zb=np.where(mb,b.mean(0),0.)
        p,va,vb,log_evidence=infer(za,zb,ma,mb)
        if t==0:p0=p.copy()
        h=int(p.argmax())
        choice=choose(p,va,vb,ma,mb,coins[t],mode) if t<steps else None
        trace.append(dict(step=t,h=h,conf=float(p[h]),query=choice,log_bf=log_evidence))
        if choice is None:break
        (ma,mb)[choice[0]][choice[1]]=True
    h,raw,merged=estimate_alignment(a,b,ma,mb,p)
    final_logos=np.mean(merged,axis=0)
    return dict(h=h,raw=raw,merged=merged,final=final_logos,ma=ma,mb=mb,p=p,p0=p0,trace=trace,log_bf=log_evidence)
