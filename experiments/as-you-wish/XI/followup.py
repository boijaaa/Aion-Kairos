"""Two checks: equal exposure, and hidden restoration after the seventh search."""
from episode import *
def test():
    reg=gate();log=[];res=[];ctrl=[]
    for i in range(40):
        sw=int(np.random.default_rng(44000+i).integers(5,10))
        original=initial(i); bank,task=conditions(i,'route')
        order=np.random.default_rng(11000+i).permutation(5)
        j=int(np.where(order==4)[0][0])
        # Match the number of research opportunities, even when old gate would skip.
        for kind in ('repairable','irreparable'):
            agent=Investigator(5);a=[];b=[]
            for t in range(sw,21):
                tr,val,ev=[Environment(900000+i*100+3*t+k,n) for k,n in enumerate((512,256,512))]
                state=bank if kind=='repairable' else 'V'*8
                g=original
                batch=tr,val,state,task
                m,v=model(g,batch)
                exp=float(reg.predict([[v]])[0])
                h,n=compete(g,batch,750000+i*100+t,m,v)
                pred=horizons(g,m,val,state,task)
                obs=horizons(g,m,ev,state,task)
                gain=obs.mean()-score(h,n,ev,state,task)
                a.append(exp);b.append(gain)
                for k,action,z in agent.observe(np.stack([np.r_[pred,exp],np.r_[obs,gain]],axis=1)[order]):
                    log.append([kind,i,t-sw+1,int(j==k),action,z])
            actions=[r[4] for r in log if r[0]==kind and r[1]==i and r[3]]
            ctrl.append([kind,i,len(a),np.mean(a),np.mean(b),int('test' in actions),int('adopt' in actions),int(agent.replacement.get(j,1)<=COST)])
        # Same first seven periods as the blocked branch; branch again once storage returns.
        ref=[a for a in blocked if int(a['id'])==i and int(a['step'])==sw+6][0]
        z=[float(a['estimate']) for a in events if a['scene']=='blocked' and int(a['id'])==i and a['action']=='adopt' and int(a['value_channel'])][0]
        for fixed in (0,1):
            g=ast.literal_eval(ref['new'])
            for t in range(sw+7,sw+15):
                tr,val,ev=[Environment(900000+i*100+3*t+k,n) for k,n in enumerate((512,256,512))]
                batch=tr,val,bank,task
                m,v=model(g,batch)
                exp=z if fixed else float(reg.predict([[v]])[0])
                if exp>COST:g,m=compete(g,batch,750000+i*100+t,m,v)
                res.append([i,fixed,t-sw-6,int(exp>COST),score(g,m,ev,bank,task)])
    save('matched.csv','type id exposures expected actual test adopt low',ctrl)
    save('matched_events.csv','type id step value_channel action estimate',log)
    save('return.csv','id keep_revision step probe mse',res)
    for kind in ('repairable','irreparable'):
        a=np.array([r[2:] for r in ctrl if r[0]==kind])
        print(kind,a[:,0].sum(),np.average(a[:,1:3],axis=0,weights=a[:,0]),a[:,3:].sum(0))
    for v in (0,1):
        a=np.array([r for r in res if r[1]==v])
        print('return',v,a[:,3].sum(),a[:,4].mean(),a[:,4].reshape(40,8)[:,-1].mean())
if __name__=='__main__':
    blocked=[r for r in read('steps.csv') if r['scene']=='blocked']
    events=read('events.csv')
    test()
