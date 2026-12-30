from study import *
from investigator import Investigator
def read(name):
    with (D/name).open() as f:return list(csv.DictReader(f))
def gate():
    x=read('stationary.csv')
    a=np.array([[float(r[k]) for k in ('error','gain')] for r in x])
    return DecisionTreeRegressor(max_depth=3,min_samples_leaf=30,random_state=17).fit(a[:,:1],a[:,1])
def horizons(g,m,e,b,r):
    return ((np.clip(features(e,b,g)@m[0]+m[1],0,1)-e.future[r])**2).mean(0)
def episode(i,scene,seq,reg,old,output,events):
    g=initial(i)
    switch=int(old[0]['switch'])
    order=np.random.default_rng(11000+i).permutation(5)
    j=int(np.where(order==4)[0][0])
    agent=Investigator(5)
    for t,(tr,val,ev) in enumerate(seq):
        bank,task=conditions(i,scene if t>=switch else 'stable')
        batch=tr,val,bank,task
        m,v=model(g,batch)
        exp=float(reg.predict([[v]])[0])
        eff=agent.replacement.get(j,exp)
        active=eff>COST
        h,n=compete(g,batch,750000+i*100+t,m,v) if active else (g,m)
        pred=horizons(g,m,val,bank,task)
        obs=horizons(g,m,ev,bank,task)
        loss_new=score(h,n,ev,bank,task)
        gain=obs.mean()-loss_new if active else np.nan
        values=np.stack((np.r_[pred,exp],np.r_[obs,gain]),axis=1)
        # Results become visible only AFTER acting. The last column is not labelled to the learner.
        if j not in agent.replacement:
            assert str(h)==old[t]['new'] and abs(float(old[t]['after'])-loss_new)<1e-10
        output.append([i,scene,t,switch,j,int(active),exp,eff,loss_new,float(old[t]['after']),int(old[t]['probe']),*values[order].flatten()])
        for k,action,z in agent.observe(values[order]):
            events.append([i,scene,t,switch,k,int(k==j),action,z])
        g=h

def run():
    data=read('steps.csv');reg=gate();out=[];events=[]
    for i in range(40):
        seq=[tuple(Environment(900000+100*i+t*3+k,n) for k,n in enumerate((512,256,512))) for t in range(21)]
        for s in SCENES:
            old=[a for a in data if a['scene']==s and int(a['id'])==i]
            episode(i,s,seq,reg,old,out,events)
    save('trace.csv','id scene t switch value_index active expected used mse old_mse old_active '+' '.join('p%d y%d'%(k,k) for k in range(5)),out)
    save('events.csv','id scene t switch index value_channel action estimate',events)
if __name__=='__main__':run()
