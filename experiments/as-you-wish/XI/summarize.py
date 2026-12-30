from episode import *
from collections import Counter
def summarize():
    ev=read('events.csv');tr=read('trace.csv')
    assert len(tr)==4200
    out=[];cases=[]
    for s in SCENES:
        t=[a for a in tr if a['scene']==s and int(a['t'])>=int(a['switch'])]
        e=[a for a in ev if a['scene']==s and int(a['t'])>=int(a['switch'])]
        ns=[]
        for j in range(40):
            a=[r for r in t if int(r['id'])==j]
            b=[r for r in e if int(r['id'])==j]
            def first(kind,flag='1'):
                return next((int(r['t'])-int(r['switch'])+1 for r in b if r['value_channel']==flag and r['action']==kind),0)
            test=first('test');adopt=first('adopt')
            changed=sum(int(r['active'])!=int(r['old_active']) for r in a)
            ns.append([bool(test),bool(adopt),bool(changed),bool(first('test','0')),bool(first('adopt','0'))])
            cases.append([s,j,test,adopt,changed])
        def vec(k):return np.array([float(r[k]) for r in t])
        row=[s,*np.sum(ns,axis=0),len(t),int(vec('old_active').sum()),int(vec('active').sum()),vec('old_mse').mean(),vec('mse').mean(),(vec('old_mse')+COST*vec('old_active')).mean(),(vec('mse')+COST*vec('active')).mean()]
        out.append(row)
        print(s,*row[1:])
        print(Counter((r[2],r[3]) for r in cases if r[0]==s))
    save('results.csv','scene test adopt behavior_change any_other_test any_other_adopt periods old_count new_count old_error new_error old_cost_included new_cost_included',out)
    save('cases.csv','scene id first_test first_adopt changed_periods',cases)
if __name__=='__main__':summarize()
