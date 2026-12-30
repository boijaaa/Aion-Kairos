"""As You Wish VIII. Finite synthesis with binary bandit feedback."""
import csv
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
with (D/'calibration.csv').open() as f:
    data=list(csv.DictReader(f))
Q={w:sum(int(r['correct']) for r in data if int(r['width'])==w)/80000 for w in (32,64,128)}
N=40
# Each fragment is a composition of zero, one, or two unary operations.
WORDS=('','n','j','nn','nj','jn','jj')
def apply(value,word,key):
    for op in word:value=value^(key if op=='j' else 1)
    return value

class Lab:
    def __init__(self,seed):
        r=np.random.default_rng(seed)
        self.slots=r.permutation(list('II MMM VVV'.replace(' ','')))
        self.buttons=r.permutation(4)
    def samples(self,program,seed,n,q,broken=False,balanced=False):
        r=np.random.default_rng(seed)
        label=np.arange(n)%4 if balanced else r.integers(4,size=n)
        s=(n,12)
        u=r.integers(2,size=s,dtype=np.int8)
        k=r.integers(2,size=s,dtype=np.int8)
        w,m,b=[(label[:,None]==i).astype(np.int8) for i in (1,2,3)]
        # Only the environment knows which state changed.
        now=u^w; reader=k^b
        views=[u^k^m,now^reader]
        for pre,slot,post in program:
            value=apply(u,WORDS[pre],k)
            kind=self.slots[slot]
            if kind=='V':value=r.integers(2,size=s,dtype=np.int8)
            elif kind=='M' or broken:value=value^m
            views.append(apply(value,WORDS[post],reader))
        signals=np.stack(views,axis=2)
        signals^=(r.random(signals.shape)>=q).astype(np.int8)
        # Only disagreement patterns reach the decision maker.
        f=(signals[:,:,1:]^signals[:,:,:1])@(1<<np.arange(len(views)-1))
        target=self.buttons[label]
        def failure(buttons):
            return (buttons!=target).astype(int)
        return f,failure

def learn(f,err,r):
    # One random answer per training example, no retries. Retain successful histories.
    a=r.integers(4,size=len(f))
    ok=1-err(a)
    d=1<<int(np.ceil(np.log2(max(2,f.max()+1))))
    cnt=np.bincount((a[:,None]*d+f).ravel(),weights=np.repeat(ok,f.shape[1]),minlength=4*d).reshape(4,d)
    return np.log((cnt+1)/(cnt.sum(axis=1,keepdims=True)+d))
def predict(model,f):
    return np.argmax(model[:,f].sum(axis=2),axis=0)

def random_line(r):
    return (int(r.integers(7)),int(r.integers(8)),int(r.integers(7)))
def mutate(prog,r):
    p=list(prog)
    i=int(r.integers(len(p)))
    line=list(p[i])
    j=int(r.integers(3));line[j]=int(r.integers((7,8,7)[j]))
    p[i]=tuple(line)
    return tuple(p)

def evaluate(lab,prog,seed,broken):
    r=np.random.default_rng(seed)
    f,err=lab.samples(prog,seed+1,512,Q[64],broken)
    model=learn(f,err,r)
    x,e=lab.samples(prog,seed+2,192,Q[64],broken)
    return (1-e(predict(model,x))).mean(),model

def search(lab,seed,broken=False,blind=False):
    r=np.random.default_rng(seed)
    history=[];log=[];seen=set()
    # Two registers maximum. Edits are proposed only after nonzero failure.
    for g in range(6):
        for t in range(8):
            while True:
                if g==0:
                    p=() if t==0 else (random_line(r),)
                else:
                    parent=history[int(r.integers(min(4,len(history))))][1]
                    if not parent or (len(parent)<2 and r.random()<.5):
                        p=parent+(random_line(r),)
                    elif r.random()<.25:p=(random_line(r),random_line(r))
                    else:p=mutate(parent,r)
                if p not in seen:break
            seen.add(p)
            score,model=evaluate(lab,p,seed+100+10*len(seen),broken)
            if not p:initial=(p,model)
            history.append((r.random() if blind else score,p,model))
            log.append((g,t,p,score))
        history.sort(key=lambda a:-a[0])
        if history[0][0]>=1:break
    return initial,history[0][1:],log

def describe(lab,p):
    result=[]
    for i,j,k in p:
        a,b=WORDS[i].count('j')%2,WORDS[k].count('j')%2
        kind=lab.slots[j]
        result.append(kind+('old' if a and not b else 'read' if b and not a else 'other'))
    return result
def save(path,header,rows):
    with (D/path).open('w',newline='') as f:
        w=csv.writer(f);w.writerow(header.split());w.writerows(rows)
def run():
    trials=[];hist=[];pieces=[]
    for index in range(N):
        seed=810000+index*10000
        lab=Lab(seed)
        initial,best,log=search(lab,seed+4)
        _,blind,_=search(lab,seed+4,blind=True)
        _,common,_=search(lab,seed+4,broken=True)
        for g,t,p,score in log:hist.append([index,g,t,str(p),score])
        one=max([row for row in log if len(row[2])==1],key=lambda a:a[3])
        op=one[2]
        _,om=evaluate(lab,op,seed+4+100+10*(log.index(one)+1),False)
        for mode,(p,model),broken in [('base',initial,False),('blind',blind,False),('single',(op,om),False),('search',best,False),('shared_train',common,True),('shared_test',best,True)]:
            tag=describe(lab,p)
            pieces.append([index,mode,''.join(lab.slots),str(p),' '.join(tag),int('Iold' in tag and 'Iread' in tag)])
            for width in (32,64,128):
                f,e=lab.samples(p,seed+2000+width,2000,Q[width],broken,True)
                choices=predict(model,f)
                correct=(1-e(choices)).reshape(-1,4).sum(0)
                trials.append([index,mode,width,*correct,int(correct.sum())])
    save('runs.csv','seed_id mode width same world memory self correct',trials)
    save('programs.csv','seed_id mode slots code behavior complete',pieces)
    save('history.csv','seed_id generation candidate code validation',hist)
    summary=[]
    for mode in dict.fromkeys(a[1] for a in trials):
        for width in Q:
            v=np.array([a[3:] for a in trials if a[1:3]==[mode,width]])
            row=[mode,width,*v.sum(0),v[:,-1].mean()/2000,np.median(v[:,-1])/2000]
            summary.append(row);print(*row)
    save('summary.csv','mode width same world memory self correct accuracy median',summary)
if __name__=='__main__':run()
