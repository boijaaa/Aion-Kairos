"""Recompute all trajectories and first crossings with a separate, direct neighborhood lookup."""
from wake import *
def verify():
    H,freq=histories()
    for rule,a in H.items():
        x=np.zeros(257,dtype=int);x[128]=1
        for m in a:
            assert x.sum()==m
            index=np.roll(x,1)*4+2*x+np.roll(x,-1)
            x=(rule>>index)&1
    for r in read('shanti/results/summary.csv'):
        if r['mode']=='varied':
            for j in (32,128,256):
                assert abs(sum(n*H[k][j] for k,n in freq[int(r['dose'])].items())/4096-float(r['mean_marks'+str(j)]))<1e-8
    cases=read('runs.csv')
    for r in cases:
        a=H[int(r['rule'])]
        if r['memory']=='blank':a=[0]*257
        if r['memory']=='frozen':a=[1]*257
        first=next((t for t,x in enumerate(a) if (257-x)*float(r['low'])+x*float(r['mark'])>257*COST),-1)
        assert first==int(r['first'])
    pairs=read('pairs.csv')
    av=[];detail=[]
    for mode in ['blank','frozen','mean','median','last','uniform','absolute','best','old_expectation']:
        weights=np.zeros(40); counts=Counter()
        for r in cases:
            if r['dose']!='16' or int(r['first'])<0:continue
            if (r['memory'].startswith('item') if mode=='uniform' else r['memory']==mode):
                n=int(r['weight'])
                weights[int(r['bird'])]+=n
                counts[int(r['first'])]+=n
        weights/=4096*(7 if mode=='uniform' else 1)
        for i,p in enumerate(weights):detail.append([mode,i,p])
        row=[mode,int((weights>0).sum()),weights.mean(),min(counts,default=''),max(counts,default='')]
        for scene in ['route','blocked']:
            gains=np.array([float(r['no_probe'])-float(r['probe']) for r in pairs if r['scene']==scene]).reshape(40,12)
            avg=gains.mean(axis=1)
            row.extend([np.average(avg,weights=weights) if weights.sum() else '',weights@(avg-COST)/40,weights@((gains>COST).mean(1))/weights.sum() if weights.sum() else ''])
        print(*row);av.append(row)
    save('verified.csv','memory eligible probability first last restored_gain restored_net restored_pays blocked_gain blocked_net blocked_pays',av)
    save('individual.csv','memory bird probability',detail)
    print('checked',len(cases),len(H))
if __name__=='__main__':verify()
