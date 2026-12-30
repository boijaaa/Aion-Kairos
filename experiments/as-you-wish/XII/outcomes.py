"""Evaluate actual 16-candidate research against no search using paired counterfactuals."""
from wake import *
def run():
    records=[];results=[]
    # Freeze internal decisions before evaluating either external world.
    decisions=read('runs.csv')
    weights=Counter()
    for r in decisions:
        if int(r['dose'])==16 and int(r['first'])>=0:
            weights[r['memory'],int(r['bird'])]+=int(r['weight'])/4096
    for i,g,t,v,low,prior in snapshot():
        for rep in range(12):
            seed=900000+i*100+3*t+rep*1000000
            tr,val,ev=[Environment(seed+k,n) for k,n in enumerate((512,256,512))]
            for scene in ['blocked','route']:
                bank,task=conditions(i,scene)
                batch=tr,val,bank,task
                m,err=model(g,batch)
                h,n=compete(g,batch,750000+i*100+t+rep*1000000,m,err)
                a=score(g,m,ev,bank,task);b=score(h,n,ev,bank,task)
                records.append([scene,i,rep,a,b,a-b,int(g!=h)])
    save('pairs.csv','scene bird rep no_probe probe gain changed',records)
    for scene in ('blocked','route'):
        sel=[r for r in records if r[0]==scene]
        for code in ('blank','mean','median','last','absolute','best','old_expectation','matched_random','all'):
            def w(i):
                if code=='all':return 1
                if code=='matched_random':return sum(weights['best',j] for j in range(40))/40
                return weights[code,i]
            n=sum(w(i) for i in range(40))
            raw=sum(w(r[1])*r[5] for r in sel)/12
            incidents=sum(w(r[1])*(r[5]>COST) for r in sel)/12
            results.append([scene,code,n,raw/n if n else '',(raw-COST*n)/40,incidents/n if n else ''])
    save('results.csv','scene memory expected_birds gain_per_probe net_per_bird fraction_above_cost',results)
if __name__=='__main__':run()
