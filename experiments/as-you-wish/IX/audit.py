"""Enumerate noiseless possibilities without using apply() or the learned decision table."""
from itertools import product
from collections import Counter
from ast import literal_eval
from run import *
def records(f):
    with (D/f).open() as file:return list(csv.DictReader(file))
def instruction(x,i,mask):
    for symbol in WORDS[i]:
        x=1-x if symbol=='n' else (x+mask)%2
    return x
def signature(slots,program,kind):
    hist=Counter()
    w,m,s=(int(kind==i) for i in (1,2,3))
    for u,k,a,b in product([0,1],repeat=4):
        values=[(u+k+m)%2,(u+w+k+s)%2]
        for z,(i,h,j) in enumerate(program):
            if h>=8:
                values.append(instruction(instruction((u+w)%2,i,(k+s)%2),j,(k+s)%2))
                continue
            old=instruction(u,i,k)
            v={'M':(old+m)%2,'I':old,'V':(a,b)[z]}[slots[h]]
            values.append(instruction(v,j,(k+s)%2))
        hist[tuple(int(x!=values[0]) for x in values[1:])]+=1
    return tuple(sorted(hist.items()))
def groups(slots,program):
    return len({signature(slots,program,k) for k in range(4)})
def audit():
    result=[];summ=[]
    for rec in records('selected.csv'):
        i=int(rec['id']);m=rec['mode'];bank=rec['slots'];p=literal_eval(rec['program'])
        train,val,test=generate(i)
        # After search freezes, use known causes only for an external decoding probe.
        def probe(prog):
            x=train.read(prog,bank); y=test.read(prog,bank)
            centers=np.array([x[train.truth==j].mean(axis=0) for j in range(4)])
            z=((y[:,None]-centers)**2).sum(2).argmin(1)
            return (z==test.truth).mean(), (z[test.truth==3]==3).mean()
        tag=[]
        for a,j,b in p:
            if j>=8:tag.append('now');continue
            old=WORDS[a].count('j')%2;now=WORDS[b].count('j')%2
            tag.append(bank[j]+('old' if old and not now else 'read' if now and not old else 'other'))
        sig=[signature(bank,p,j) for j in range(4)]
        sep=len(set(sig))
        # Self must separate from all three other states, not only from stable.
        selfsep=int(sig[3] not in sig[:3])
        g0=max([groups(bank,p[:j]+p[j+1:]) for j in range(len(p))] or [0])
        acc,hit=probe(p)
        result.append([i,m,' '.join(tag),int(any(j<8 for _,j,_ in p)),int('Iold' in tag or 'Iread' in tag),int('Iread' in tag or 'Mread' in tag),sep,selfsep,g0,acc,hit,probe(())[0],float(rec['baseline']),float(rec['test'])])
    for m in ('equal','different','rotated','shared','blind'):
        r=[a for a in result if a[1]==m]
        a=np.array([row[3:] for row in r])
        s=[m,*a[:,:3].sum(0).astype(int),sum(a[:,3]==4),int(a[:,4].sum()),*a[:,6:].mean(0),sum(a[:,-1]<a[:,-2])]
        print(s);print(Counter(tuple(sorted(x[2].split())) for x in r).most_common(5))
        summ.append(s)
    save('audit.csv','id mode behavior saved independent reread groups self_distinct removal_max accuracy self_recall initial_accuracy baseline test',result)
    save('summary.csv','mode saved independent reread complete self_distinct accuracy self_recall initial_accuracy baseline test improved',summ)
if __name__=='__main__':audit()
