from pathlib import Path
from itertools import combinations
import csv
import numpy as np
from scipy.optimize import linear_sum_assignment
from sklearn.metrics import adjusted_rand_score
from simulate import distributions,sample
from discovery import fit,counts,assign
D=Path(__file__).resolve().parent
names=['same','world','memory','self']
# M editable summary, C current judgement, R re-read old raw material, A archived independent decision
views={'MC':[0,1],'MCR':[0,1,2],'MCA':[0,1,3],'MCRA':[0,1,2,3]}
def save(name,header,rows):
    with (D/name).open('w',newline='') as f:
        out=csv.writer(f);out.writerow(header.split());out.writerows(rows)

def sample_noise():
    P=distributions()
    results=[]
    for width in (32,64,128):
        draw=sample(P,40000,7300+width)
        for g in (0,1):
            correct=int(((draw(g,width).sum(1)>0)==g).sum())
            results.append([width,g,correct,40000])
    save('calibration.csv','width goal correct total',results)
    return {w:sum(a for b,g,a,n in results if b==w)/80000 for w in (32,64,128)}

def generate(q,n,seed):
    # Independent records, balanced goal polarity. Changes act on the sources
    # before applying the symmetric error channel calibrated from VI.
    rng=np.random.default_rng(seed)
    y=np.repeat(np.arange(4),n)
    rng.shuffle(y)
    goal=rng.integers(0,2,(len(y),12))
    current_world=goal^(y[:,None]==1)
    summary=goal^(y[:,None]==2)
    now=current_world^(y[:,None]==3)
    replay=goal^(y[:,None]==3)
    latent=np.stack((summary,now,replay,goal),axis=2)
    return (latent^(rng.random(latent.shape)>=q)).astype(int),y

def labels(model,h,y):
    # Evaluator only, maps clusters to names on a separate calibration split.
    z=assign(model,h)
    tab=np.zeros((len(model[1]),4),int)
    np.add.at(tab,(z,y),1)
    return tab.argmax(1)

def evaluate(width,view,train,cal,test):
    idx=views[view]
    tr=counts(train,idx)
    model,bics=fit(tr)
    mapping=labels(model,counts(cal[0],idx),cal[1])
    z=assign(model,counts(test[0],idx))
    pred=mapping[z]; y=test[1]
    tab=np.zeros((4,4),int)
    np.add.at(tab,(y,pred),1)
    rec=[width,view,len(mapping),np.mean(y==pred),adjusted_rand_score(y,z),*np.diag(tab)]
    print(rec[:5],tab.tolist(),flush=True)
    return rec,bics,tab,z,pred,model,mapping

def run():
    qs=sample_noise()
    print(qs)
    records=[];bs=[];mats=[];details=[];params=[]
    for w,q in qs.items():
        train,_=generate(q,600,7100+w)
        cal=generate(q,200,8100+w)
        test=generate(q,500,9100+w)
        for view in views:
            rec,bics,tab,z,pred,model,mapping=evaluate(w,view,train,cal,test)
            records.append(rec);bs.append([w,view,*bics])
            mats.extend([[w,view,names[j],*row] for j,row in enumerate(tab)])
            details.extend([[w,view,i,int(y),int(a),int(b)] for i,(y,a,b) in enumerate(zip(test[1],z,pred))])
            params.extend([[w,view,j,mapping[j],model[1][j],' '.join(map(str,row))] for j,row in enumerate(model[2])])
    save('results.csv','width view clusters accuracy ARI same world memory self',records)
    save('selection.csv','width view BIC1 BIC2 BIC3 BIC4 BIC5 BIC6 BIC7',bs)
    save('confusion.csv','width view actual same world memory self',mats)
    save('trials.csv','width view case truth cluster named',details)
    save('components.csv','width view cluster name weight probabilities',params)
if __name__=='__main__':run()
