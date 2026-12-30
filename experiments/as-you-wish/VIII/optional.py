"""Allow every line to use only the present, without writing anything."""
import run as core
from run import *
class Choice(Lab):
    def samples(self,program,seed,n,q,broken=False,balanced=False):
        r=np.random.default_rng(seed)
        label=np.arange(n)%4 if balanced else r.integers(4,size=n)
        s=(n,12)
        u=r.integers(2,size=s,dtype=np.int8)
        k=r.integers(2,size=s,dtype=np.int8)
        w,m,b=[(label[:,None]==i).astype(np.int8) for i in (1,2,3)]
        now=u^w; reader=k^b
        views=[u^k^m,now^reader]
        for pre,slot,post in program:
            if slot>=8:
                # Present-only line is executed twice in the current context.
                value=apply(now,WORDS[pre],reader)
            else:
                value=apply(u,WORDS[pre],k)
                kind=self.slots[slot]
                if kind=='V':value=r.integers(2,size=s,dtype=np.int8)
                elif kind=='M' or broken:value=value^m
            views.append(apply(value,WORDS[post],reader))
        signals=np.stack(views,axis=2)
        signals^=(r.random(signals.shape)>=q).astype(np.int8)
        f=(signals[:,:,1:]^signals[:,:,:1])@(1<<np.arange(len(views)-1))
        target=self.buttons[label]
        return f,lambda y:(y!=target).astype(int)

def line(r):
    return (int(r.integers(7)),int(r.integers(16)),int(r.integers(7)))
def edit(prog,r):
    a=list(prog);i=int(r.integers(len(a)))
    b=list(a[i]);j=int(r.integers(3));b[j]=int(r.integers((7,16,7)[j]))
    a[i]=tuple(b)
    return tuple(a)
def main():
    core.random_line=line;core.mutate=edit
    rows=[]
    for i in range(N):
        seed=10000*i+2010000
        lab=Choice(seed)
        for blind in [False,True]:
            _,(p,model),_=search(lab,seed+4,blind=blind)
            f,e=lab.samples(p,seed+2064,2000,Q[64],False,True)
            stored=[a for a in p if a[1]<8]
            rows.append([i,'blind' if blind else 'search',''.join(lab.slots),str(p),len(stored),' '.join(describe(lab,stored)),int((1-e(predict(model,f))).sum())])
    save('optional.csv','seed_id mode slots code writes stored_behavior correct',rows)
    for m in ('blind','search'):
        z=[a for a in rows if a[1]==m]
        print(m,[sum(a[4]==j for a in z) for j in range(3)],sum(a[-1] for a in z)/80000)
if __name__=='__main__':main()
