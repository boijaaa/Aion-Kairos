"""Check frozen clusters on held-out series, prove collisions and test shared corruption."""
import csv, math
import numpy as np
from run import D,generate,views,save
def rows(f):
    with (D/f).open() as file:return list(csv.DictReader(file))
def signature(a,idx):
    # Independent implementation of orientation-free observation.
    return tuple(a[i]^a[idx[0]] for i in idx[1:])
def run():
    codes={'same':(0,0,0,0),'world':(0,1,0,0),'memory':(1,0,0,0),
           'self':(0,1,1,0),'shared':(1,0,0,1)}
    for view,idx in views.items():
        parts={k:signature(v,idx) for k,v in codes.items()}
        print(view,parts)
        assert parts['shared']==parts['self']
    co=rows('components.csv');alltrials=rows('trials.csv')
    extra=[]
    for w in (32,64,128):
        q=sum(int(r['correct']) for r in rows('calibration.csv') if int(r['width'])==w)/80000
        test,y=generate(q,500,9100+w)
        for view,idx in views.items():
            models=[a for a in co if a['view']==view and int(a['width'])==w]
            pars=[(math.log(float(a['weight'])),[math.log(float(v)) for v in a['probabilities'].split()],int(a['name'])) for a in models]
            def classify(mat):
                h=[0]*(2**(len(idx)-1))
                for row in mat:
                    pat=signature(row,idx)
                    h[sum(int(b)*(2**j) for j,b in enumerate(pat))]+=1
                z=max(range(len(pars)),key=lambda k:pars[k][0]+sum(n*v for n,v in zip(h,pars[k][1])))
                return z,pars[z][2]
            subset=[r for r in alltrials if r['view']==view and int(r['width'])==w]
            assert len(subset)==2000
            ok=0
            for r,t,u in zip(subset,test,y):
                z,p=classify(t)
                assert (z,p,u)==(int(r['cluster']),int(r['named']),int(r['truth']))
                ok+=int(p==u)
            result=next(r for r in rows('results.csv') if int(r['width'])==w and r['view']==view)
            assert abs(ok/2000-float(result['accuracy']))<1e-10
            if view=='MCRA':
                # Same 500 memory examples, additionally perturb the older backup.
                tab=[0]*4
                for t in test[y==2]:
                    altered=t.copy();altered[:,3]^=1
                    z,p=classify(altered)
                    tab[p]+=1
                    assert classify(1-altered)==(z,p)
                extra.append([w,*tab])
    print(extra)
    save('shared.csv','width same world memory self',extra)
    print('24,000 classifications verified.')
if __name__=='__main__':run()
