"""Matched retrospective budgets. Record whole-stream losses before outcomes."""
from check import rows
from study import *
def run_timing():
    records=rows('steps.csv')
    output=[]
    for i in range(40):
        base=initial(i);b0=slots(i);bank=switchbank(base,b0)
        train=generate(i)[0]
        a=learn(features(train,b0,base),train.future['different'],base)
        z=[r for r in records if r['scene']=='route' and int(r['id'])==i]
        start=int(z[0]['switch']);n=sum(int(r['probe']) for r in z)
        stream=[tuple(Environment(900000+i*100+t*3+k,size) for k,size in enumerate([512,256,512])) for t in range(21)]
        for rep in range(-1,10):
            if rep==-1:times=[t for t,row in enumerate(z) if int(row['probe'])]
            else:times=np.random.default_rng(777000+rep*100+i).choice(21,n,replace=False)
            trials=[]
            g,m=base,a
            for t,(tr,val,ev) in enumerate(stream):
                active=b0 if t<start else bank
                task='different';batch=(tr,val,active,task)
                err=score(g,m,ev,active,task)
                if t>=start:trials.append(err)
                m,v=model(g,batch)
                if t in times:g,m=compete(g,batch,750000+i*100+t,m,v)
                if rep==-1:assert abs(err-float(z[t]['before']))<1e-12 and str(g)==z[t]['new']
            output.append([i,rep,start,n,sum(t>=start for t in times),np.mean(trials),np.mean(trials[:5])])
    save('timing.csv','id repetition switch budget after_switch mean first5',output)
    a=np.array(output).reshape(40,11,-1)
    print(a[:,0,:].mean(0),a[:,1:,:].mean((0,1)),(a[:,0,-2]<a[:,1:,-2].mean(1)).sum())
if __name__=='__main__':run_timing()
