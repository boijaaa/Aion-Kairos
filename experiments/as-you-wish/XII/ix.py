"""IX: no buttons, correctness labels or audit indicators in the learner."""
import numpy as np
from pathlib import Path
from itertools import combinations
import csv
D=Path(__file__).resolve().parent
with (D/'calibration.csv').open() as f:
    Q=sum(int(a['correct']) for a in csv.DictReader(f) if a['width']=='64')/80000
WORDS=('','n','j','nn','nj','jn','jj')
N=40
RATES={'equal':[0,.60,.60,.60],'different':[0,.95,.60,.25],
       'rotated':[0,.25,.95,.60],'shared':[0,.95,.60,.25]}
def save(name,header,rows):
    with (D/name).open('w',newline='') as f:
        wr=csv.writer(f);wr.writerow(header.split());wr.writerows(rows)
def slots(i):return ''.join(np.random.default_rng(900+i).permutation(list('IIMMMVVV')))
def op(x,i,k):
    for a in WORDS[i]:x=x^(k if a=='j' else 1)
    return x
class Environment:
    def __init__(self,seed,n):
        r=np.random.default_rng(seed)
        cause=np.arange(n)%4;r.shuffle(cause)
        self.truth=cause
        self.w,self.m,self.s=[(cause[:,None]==i).astype(np.int8) for i in (1,2,3)]
        shape=(n,12)
        self.u,self.k,self.a,self.b=[r.integers(2,size=shape,dtype=np.int8) for _ in range(4)]
        self.noise=(r.random((4,n,12))>Q).astype(np.int8)
        self.M=self.u^self.k^self.m^self.noise[0]
        self.C=self.u^self.w^self.k^self.s^self.noise[1]
        # After a change ends, the original state returns. Future is always
        # the same observable: noisy disagreement between M and C.
        survive=r.random((n,4))
        future_noise=(r.random((2,n,4,12))>Q).astype(np.int8)
        self.future={}
        for name,rates in RATES.items():
            live=np.cumprod(survive<np.array(rates)[cause,None],axis=1)
            self.future[name]=(live[:,:,None]^future_noise[0]^future_noise[1]).mean(2)
    def read(self,p,bank):
        views=[self.M,self.C]
        for z,(pre,h,post) in enumerate(p):
            if h>=8:
                v=op(self.u^self.w,pre,self.k^self.s)
            else:
                v=op(self.u,pre,self.k)
                if bank[h]=='V':v=(self.a,self.b)[z]
                if bank[h]=='M':v=v^self.m
            views.append(op(v,post,self.k^self.s)^self.noise[2+z])
        return np.column_stack([(a!=b).sum(1) for a,b in combinations(views,2)])/12

def line(r):return tuple(int(r.integers(j)) for j in (7,16,7))
def edit(r,p):
    i=int(r.integers(len(p)))
    a=list(p);v=list(a[i]);j=int(r.integers(3));v[j]=int(r.integers((7,16,7)[j]))
    a[i]=tuple(v);return tuple(a)
def fit(x,y):
    a=x-x.mean(0)
    beta=np.linalg.solve(a.T@a+np.eye(a.shape[1])*.1,a.T@(y-y.mean(0)))
    return beta,y.mean(0)-x.mean(0)@beta
def loss(x,y,model):
    return np.square(np.clip(x@model[0]+model[1],0,1)-y).mean()
def search(read,ytrain,yval,seed,blind=False):
    # read returns anonymous mismatch counts only.
    r=np.random.default_rng(seed)
    log=[];hist=[];seen=set()
    for g in range(6):
        for j in range(8):
            while True:
                if g==0:p=() if not j else (line(r),)
                else:
                    p=hist[int(r.integers(4))][1]
                    if not p or (len(p)<2 and r.random()<.5):p=p+(line(r),)
                    elif r.random()<.25:p=(line(r),line(r))
                    else:p=edit(r,p)
                if p not in seen:break
            seen.add(p)
            x,v=read(p)
            model=fit(x,ytrain)
            err=loss(v,yval,model)
            hist.append((r.random() if blind else err,p,model))
            log.append([g,j,str(p),err])
        hist.sort(key=lambda a:a[0])
    return hist[0][1:],log
def generate(i):
    return [Environment(90000+10*i+j,n) for j,n in enumerate((1024,512,2048))]
def run():
    logs=[];chosen=[]
    for i in range(N):
        train,val,test=generate(i)
        for name in ('equal','different','rotated','shared','blind'):
            bank=slots(i)
            if name=='shared':bank=bank.replace('I','M')
            task='different' if name=='blind' else name
            yt,yv,ye=[s.future[task] for s in (train,val,test)]
            def read(p):return train.read(p,bank),val.read(p,bank)
            (p,model),log=search(read,yt,yv,99000+i,name=='blind')
            logs.extend([[i,name,*row] for row in log])
            def testloss(a):
                return loss(test.read(a,bank),ye,fit(train.read(a,bank),yt))
            chosen.append([i,name,bank,str(p),testloss(()),testloss(p)])
    save('history.csv','id mode generation item program mse',logs)
    save('selected.csv','id mode slots program baseline test',chosen)
if __name__=='__main__':run()
