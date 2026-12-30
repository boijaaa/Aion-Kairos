"""As You Wish X. Learned value of extra computation, trained in stationary worlds."""
from ix import Environment,slots,generate,save,D,np,fit,loss
import csv,ast
from sklearn.tree import DecisionTreeRegressor,export_text
BASE=[r for r in csv.DictReader((D/'selected.csv').open()) if r['mode']=='different']
SCENES=('stable','duration','route','both','blocked')
DIMS=(7,16,7,7,16,7,3,4)
COST=.001
def initial(i):
    p=ast.literal_eval(BASE[i]['program'])
    return p[0]+p[1]+(0,1)
def features(e,bank,g):
    x=e.read((g[:3],g[3:6]),bank)
    if g[6]==1:x=np.column_stack((x,x*x))
    if g[6]==2:x=x[:,:1]
    return x
def learn(x,y,g):
    a=x-x.mean(0)
    reg=(.001,.1,1.,10.)[g[7]]
    b=np.linalg.solve(a.T@a+reg*np.eye(x.shape[1]),a.T@(y-y.mean(0)))
    return b,y.mean(0)-x.mean(0)@b
def model(g,batch):
    tr,val,bank,task=batch
    m=learn(features(tr,bank,g),tr.future[task],g)
    return m,loss(features(val,bank,g),val.future[task],m)
def candidates(g,seed):
    r=np.random.default_rng(seed)
    for _ in range(16):
        h=list(g)
        for j in r.choice(len(g),size=r.choice([1,1,1,2,3]),replace=False):
            h[j]=(h[j]+int(r.integers(1,DIMS[j])))%DIMS[j]
        yield tuple(h)
def compete(g,batch,seed,m,v):
    best=(v,g,m)
    for h in candidates(g,seed):
        n,s=model(h,batch)
        if s<best[0]:best=(s,h,n)
    return best[1],best[2]
def score(g,m,e,bank,task):
    return loss(features(e,bank,g),e.future[task],m)
def stationary():
    # No switch, no inherited IX procedures or failure cases supplied to training.
    r=np.random.default_rng(12504)
    logs=[]
    for j in range(600):
        g=tuple(int(r.integers(d)) for d in DIMS[:6])+(0,1)
        bank=''.join(r.permutation(list('IIMMMVVV')))
        task=r.choice(['equal','different','rotated'])
        tr,val,test=[Environment(600000+j*3+k,n) for k,n in enumerate([512,256,512])]
        batch=(tr,val,bank,task)
        m,v=model(g,batch)
        h,n=compete(g,batch,850000+j,m,v)
        gain=score(g,m,test,bank,task)-score(h,n,test,bank,task)
        logs.append([j,v,gain])
    save('stationary.csv','case error gain',logs)
    reg=DecisionTreeRegressor(max_depth=3,min_samples_leaf=30,random_state=17)
    reg.fit(np.array(logs)[:,1:2],np.array(logs)[:,2])
    (D/'gate.txt').write_text(export_text(reg,feature_names=['validation_MSE'],decimals=7),encoding='utf-8')
    return reg

def switchbank(g,bank):
    # Swap each occupied durable address with an unused volatile one.
    used=set(j for j in (g[1],g[4]) if j<8)
    free=[j for j,b in enumerate(bank) if b=='V' and j not in used]
    out=list(bank)
    for j in sorted(used):
        if bank[j]!='V':
            h=free.pop();out[j],out[h]=out[h],out[j]
    return ''.join(out)
def conditions(i,scene):
    g=initial(i);bank=slots(i)
    if scene in ('route','both'):bank=switchbank(g,bank)
    if scene=='blocked':bank='V'*8
    return bank,('rotated' if scene in ('duration','both') else 'different')
def run():
    gate=stationary()
    logs=[];final=[]
    for i in range(40):
        base=initial(i);bank0=slots(i)
        old=generate(i)[0]
        frozen=learn(features(old,bank0,base),old.future['different'],base)
        switch=int(np.random.default_rng(44000+i).integers(5,10))
        rngs=[900000+100*i+t*3 for t in range(21)]
        stream=[tuple(Environment(seed+k,n) for k,n in enumerate((512,256,512))) for seed in rngs]
        hold=Environment(970000+i,2048)
        for scene in SCENES:
            target,rate=conditions(i,scene)
            g=base;current=frozen
            for t,(train,val,ev) in enumerate(stream):
                bank,task=(target,rate) if t>=switch else (bank0,'different')
                batch=(train,val,bank,task)
                before=score(g,current,ev,bank,task)
                m,err=model(g,batch)
                expected=float(gate.predict([[err]])[0])
                do=expected>COST
                h,n=compete(g,batch,750000+i*100+t,m,err) if do else (g,m)
                baseline,_=model(base,batch)
                logs.append([i,scene,t,switch,int(do),int(g[:6]!=h[:6]),int(g[6:]!=h[6:]),err,expected,before,
                    score(g,m,ev,bank,task),score(h,n,ev,bank,task),score(base,baseline,ev,bank,task),str(g),str(h)])
                g,current=h,n
            # Fresh evaluation with all pipelines retrained on identical records.
            a=Environment(980000+i,2048)
            def test(h):
                return score(h,learn(features(a,target,h),a.future[rate],h),hold,target,rate)
            default=test(base);end=test(g)
            only_old_view=test(base[:6]+g[6:])
            only_new_view=test(g[:6]+base[6:])
            final.append([i,scene,switch,str(base),str(g),bank0,target,score(base,frozen,hold,target,rate),
                          default,end,only_old_view,only_new_view,test(base[:6]+(2,1))])
        if i%10==9:print(i+1,flush=True)
    save('steps.csv','id scene step switch probe obs_edit fit_edit validation expected before refit after baseline old new',logs)
    save('final.csv','id scene switch start end bank target frozen refit adaptive revert_view view_only bare',final)
if __name__=='__main__':run()
