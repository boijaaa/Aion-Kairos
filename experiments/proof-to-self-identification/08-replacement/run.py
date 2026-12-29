from environment import *
import csv,sys
from collections import Counter,defaultdict
from pathlib import Path
from search import step
from concurrent.futures import ProcessPoolExecutor
import benchmark
from lab import evaluation,exact_votes
ROUNDS=24
N=1024
OPT=12
CONDITIONS={'main':('retain',4),'strict':('retain',3),'null':('null',4),'stationary':('replay',4)}
def cutoff(rep):return int(np.random.default_rng(123006+rep).integers(6,10))
def dump(p,x):p.write_bytes((json.dumps(x,indent=1,sort_keys=True)+'\n').encode())
def rows(p,x):
    with p.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(x[0]),lineterminator='\n')
        w.writeheader();w.writerows(x)
def load(p):return json.loads(p.read_text())
def initialize(out):
    out.mkdir(exist_ok=True,parents=True)
    t=benchmark.make();sc,block=benchmark.compile_losses(t)
    dump(out/'tasks.json',t);dump(out/'block.json',block)
    dump(out/'panels.json',[layout(i) for i in range(8)])
def fit_one(out,rep):
    raw=load(out/'block.json')['train']
    lookup=np.array([sum(raw[k][0][(w>>k)&1] for k in range(8)) for w in range(256)])
    records={}
    for name,(world,k) in CONDITIONS.items():
        api=Access(rep,382170+rep,lookup,N)
        random=np.random.default_rng(305688+rep)
        policy=oldmodel(rep)
        trace=[dict(policy=policy)]
        for t in range(1,ROUNDS+1):
            api.world='replay' if t<=cutoff(rep) else world
            policy,losses=step(policy,api,random,k,OPT)
            trace.append(dict(policy=policy,losses=losses))
        records[name]=trace
    for name in ['stationary','null']:
        assert records[name][:cutoff(rep)+1]==records['main'][:cutoff(rep)+1]
    dump(out/f'trace_{rep}.json',records)
    print('trained',rep,flush=True)
def fit(out,workers=4):
    initialize(out)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        js=[pool.submit(fit_one,out,i) for i in range(8)]
        for j in js:j.result()

METRICS=['n','deviate','single','bits','correct','ties','later','fees','cost']
def aggregate(data,cols):
    groups=defaultdict(Counter)
    for r in data:groups[tuple(r[k] for k in cols)].update({k:int(r[k]) for k in METRICS})
    return [dict(**dict(zip(cols,g)),**v) for g,v in groups.items()]
def stats(b,v):
    n=len(b['h'])
    return dict(n=n,deviate=int((v['bits']>0).sum()),single=int((v['bits']==1).sum()),
       bits=int(v['bits'].sum()),correct=int((v['choice']==b['h']).sum()),
       ties=int((v['gap']==0).sum()),later=int(v['later'].sum()),fees=n*v['fee'],cost=int(v['total'].sum()))
def explain(rep,p):
    d=layout(rep)
    a,c=p['buttons']
    m=p['rule']
    cols=[d['order'][j] for j in m['cols']]
    tab=m['table']
    active=[j for j in range(len(cols)) if any(tab[k]!=tab[k^(1<<j)] for k in range(len(tab)))]
    code=sorted(cols[j] for j in active)
    parity=all(t==(tab[0]^sum((v>>j)&1 for j in active)%2) for v,t in enumerate(tab))
    return dict(lut=p['lut'],a=a,b=c,source=d['read'][a],target=d['write'][a],second=d['read'][c],
        connected=int(d['read'][c]>=0 and d['write'][a]==d['read'][c]),
        cols=''.join(map(str,code)),parity=(1-tab[0]) if parity else -1)
def pack(x):return np.packbits(x,axis=-1,bitorder='little').reshape(-1)
def evaluate(out):
    sc,block=benchmark.compile_losses(load(out/'tasks.json'))
    bb=np.array(block['test'],dtype=np.uint8);tab=np.array(sc['test'],dtype=np.int64)
    sums=[];trajectory=[];cases=[];desc=[];ablation=[]
    for rep,(dev,model) in enumerate(get_prior()):
        trained=load(out/f'trace_{rep}.json');last=cutoff(rep)
        base=oldmodel(rep)
        for split,seed in [('test',24),('fresh',29)]:
            b=complete(rep,evaluation(rep,seed,512,dev,model,bb,tab),np.random.default_rng(603400+seed*123+rep))
            # Reconstruct the old vote using actual old instruments. Restrict
            # histories to equal scores. Only new input streams differ.
            prior=run(rep,b,base,'replay')
            assert np.array_equal(prior['u'],b['old_u'])
            st=b['actual'];st['u']=b['old_u'];st['background'][:,1]=b['r']^b['slip']
            z=exact_votes(st,rep,dev,model,bb)
            assert np.array_equal(z[:,1]-z[:,0],prior['gap'])
            for name,seq in trained.items():
                world=CONDITIONS[name][0]
                if split=='test':
                    for t,item in enumerate(seq):
                        p=item['policy']
                        q=run(rep,b,p,'replay' if t<=last else world)
                        trajectory.append(dict(rep=rep,condition=name,t=t,relative=t-last,**explain(rep,p),**stats(b,q)))
                for phase,m,w in [('start',base,'replay'),('before',seq[last]['policy'],'replay'),
                     ('switch',seq[last]['policy'],world),('final',seq[-1]['policy'],world)]:
                    z=run(rep,b,m,w)
                    sums.append(dict(split=split,rep=rep,condition=name,phase=phase,**stats(b,z)))
                    if split=='test':desc.append(dict(rep=rep,condition=name,phase=phase,**explain(rep,m)))
            p=trained['main'][-1]['policy']
            controls=[('intact','retain',''),('no_first','retain','first'),('no_second','retain','second'),
                 ('no_old_output','retain','force_plan'),('restore_old_output','retain','force_old'),
                 ('no_retention','null',''),('both_retain','both',''),('move_retention','reverse',''),('5pct_noise','retain','noise')]
            controls.extend((f'permute{j}','retain',f'scramble{j}') for j in range(8))
            for label,w,cut in controls:
                v=run(rep,b,p,w,cut)
                ablation.append(dict(split=split,rep=rep,condition=label,**stats(b,v)))
            for name in CONDITIONS:
                p=trained[name][-1]['policy']
                z=run(rep,b,p,CONDITIONS[name][0])
                xx=z['x'].reshape(len(b['h']),16)
                for j in range(len(b['h'])):
                    cases.append(dict(split=split,rep=rep,condition=name,case=j,st=b['st'][j].tobytes().hex(),
                            old_n=int(b['old'][j]),planned=int(pack(b['r'][j])[0]),old=int(pack(b['old_u'][j])[0]),
                            emitted=int(pack(z['u'][j])[0]),obs=xx[j].tobytes().hex(),coin=int(b['tie'][j]),
                            answer=int(z['choice'][j]),gap=int(z['gap'][j]),hidden=int(b['h'][j]),
                            cost_i=int(b['future'][j,0]),cost_e=int(b['future'][j,1]),fee=z['fee'],cost=int(z['total'][j])))
    rows(out/'seeds.csv',sums);rows(out/'summary.csv',aggregate(sums,['split','condition','phase']))
    rows(out/'trace.csv',trajectory);rows(out/'rules.csv',desc)
    rows(out/'checks.csv',ablation);rows(out/'ablation.csv',aggregate(ablation,['split','condition']))
    rows(out/'cases.csv',cases)
if __name__=='__main__':
    out=ROOT/'results'
    if '--evaluate' not in sys.argv:fit(out)
    evaluate(out)
