"""Reconstruct a common side and a threshold rule using graph distances only.
The target formula and row_penalty_rule are never called here. Python 3.10+.
"""
from __future__ import annotations
from collections import deque, Counter
from pathlib import Path
from random import Random
import argparse, csv, hashlib, json, sys
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'vendor'/'aion'))
import bits as ak, minimum as base, run as graph, oracle
from vendor.epistemic import engine as ee

MASKS = ('ABC','AB','AC','BC')
TRAIN = 15
FEATURES = ('e>=j','e<=-j','x>=k+j','x<=k-j','m>=k+j','m<=k-j','z>=k+j','z<=k-j')

def require(cond, msg):
    if not cond:
        raise AssertionError(msg)

def integrity():
    for m in json.loads((ROOT/'sources.json').read_text(encoding='utf-8')):
        data=(ROOT/m['file']).read_bytes()
        require(hashlib.sha256(data).hexdigest()==m['sha256'],m['file'])

def dump(path,data):
    path.write_bytes((json.dumps(data,indent=2,ensure_ascii=False,sort_keys=True)+'\n').encode('utf8'))

def sheet(path, rows):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def only_side(n,k,allow):
    # Single target version of the original multi-source BFS. Generate the
    # graph directly from the three binary cells, without a cost formula.
    arcs=[]
    for i,word in enumerate(('000','100','010','001')):
        for a in allow:
            w=list(word)
            r='ABC'.index(a)
            w[r]=str(1-int(w[r]))
            arcs.append((i,base.TYPES[''.join(w)]))
    start=(n-3*k,k,k,k)
    d={start:0}
    queue=deque([start])
    while queue:
        h=queue.popleft()
        for i,l in arcs:
            if h[i]:
                a=list(h)
                a[i]-=1
                a[l]+=1
                z=tuple(a)
                if z not in d:
                    d[z]=d[h]+1
                    queue.append(z)
    return d

def examples():
    # Full labels prepared by experimenter. Selection sees just the labels
    # requested, except the first, exhaustive search for a common side.
    common={}
    rows={}
    cases=0
    for n in range(3,TRAIN+1):
        full={mask:graph.restricted_bfs(n,mask) for mask in MASKS}
        byk={k:{mask:only_side(n,k,mask) for mask in MASKS} for k in range(1,n//3+1)}
        for h in oracle.histograms(n):
            cases+=1
            for mask in MASKS:
                require(min(g[mask][h] for g in byk.values())==full[mask][h],(mask,h))
            best=full['ABC'][h],min(full[m][h] for m in MASKS[1:])
            at={k:(g['ABC'][h],min(g[m][h] for m in MASKS[1:])) for k,g in byk.items()}
            key=(n,h[0])
            feasible={k for k,v in at.items() if v==best}
            common[key]=common.get(key,feasible)&feasible
            require(common[key],('empty intersection',key,h))
            if tuple(sorted(h[1:]))==h[1:]:
                rows[h]=(best,at)
    return common,rows,cases

def choose_side(common):
    # Symmetric family: floor((alpha*u + beta*s + b)/d) clipped to the
    # admissible interval. The data select the coefficients.
    forms=[]
    def family():
        for d in range(1,10):
            for alpha in range(d+1):
                for beta in range(d+1):
                    for bias in range(d):
                        yield (d,alpha,beta,bias)
    total=0
    for q in family():
        total+=1
        if all(side(q,n,u) in opts for (n,u),opts in common.items()):
            forms.append(q)
    require(forms,'no common formula in this family')
    return dict(tested=total,kept=forms,selected=forms[0],order=['d','alpha','beta','bias'])

def side(form,n,u):
    d,alpha,beta,b=form
    return min(n//3,max(1,(alpha*u+beta*(n-u)+b)//d))

def encode(h,k,j):
    u,*vs=h
    e=3*k-sum(vs)
    delta=(e,*(v-k for v in sorted(vs)))
    return sum((v>=j)<<(2*i) | (v<=-j)<<(2*i+1) for i,v in enumerate(delta))

def pool(rows, form, focus):
    bank={}
    stats=Counter()
    for h,(best,at) in rows.items():
        n=sum(h)
        for k,(d,c) in at.items():
            if focus and k!=side(form,n,h[0]):
                continue
            for j in range(1,n+1):
                x=encode(h,k,j)
                value=int(c-d>=j)
                sample=dict(h=h,k=k,j=j,D=d,C=c,label=value)
                if x in bank:
                    require(bank[x]['label']==value,('collision',x,bank[x],sample))
                bank.setdefault(x,sample)
                stats[x]+=1
    return bank,stats

def install(index,bank):
    # Rebind question domain only. The original tie-break favors question
    # IDs 0..15 for actor 0, 16..31 for actor 1. Both actors access all.
    ak.Q=sorted(bank)
    ak.M=index.mask

def query(index,bank,policy='active',seed=0):
    install(index,bank)
    order=sorted(bank)
    if policy=='random':
        Random(seed).shuffle(order)
    s=index.all
    history=[]
    seen=set()
    while s:
        if not any(ak.balance(s,q) for q in ak.Q if q not in seen):
            break
        if policy=='active':
            q=ak.choose(s,len(history)%2,(True,True),seen)
        else:
            q=next(x for x in order if x not in seen)
        seen.add(q)
        bit=bank[q]['label']
        before=s.bit_count()
        yes=(s&ak.M[q]).bit_count()
        s=ak.keep(s,q,bit)
        history.append(dict(code=q,before=before,yes=yes,after=s.bit_count(),**bank[q]))
    models=[index.items[i] for i in ak.members(s)]
    # An external audit can falsify a unanimous prediction. It sees all
    # patterns, including those the active policy has not requested.
    errors=[q for q,r in bank.items() if models and ((models[0][0]>>q)&1)!=r['label']]
    require(all(all(((v^models[0][0])>>q)&1==0 for q in bank) for v,_,_ in models),'not done')
    complete=index.consistent(list(bank),[r['label'] for r in bank.values()])
    require(complete==(0 if errors else s),'full audit')
    return dict(history=history,asked=len(history),left=len(models),errors=sorted(errors),
                audited_left=complete.bit_count(),models=[
        dict(expression=p,gates=k,column=hex(v)) for v,p,k in models[:20]])

def fit(index,bank,comparisons=True):
    result=query(index,bank)
    result.update(total=len(index.items),distinct_inputs=len(bank),
                  positive=sum(t['label'] for t in bank.values()))
    if comparisons:
        require(result['audited_left']>0,'failed audit')
        fixed=query(index,bank,'ascending')
        trials=[query(index,bank,'random',i) for i in range(100)]
        require(all(w['models']==result['models'] and w['left']==result['left']
                    for w in [fixed,*trials]),'policies disagree')
        result.update(ascending=fixed['asked'],random_queries=[v['asked'] for v in trials])
    return result

def run(out):
    integrity()
    out.mkdir(parents=True,exist_ok=True)
    common,rows,cases=examples()
    form=choose_side(common)
    report=dict(train=TRAIN,histograms=cases,features=FEATURES,side=form,groups=len(common))
    print('side',form,flush=True)
    banks={}
    for name,focus in [('opt',True),('all',False)]:
        bank,counts=pool(rows,form['selected'],focus)
        banks[name]=bank
        sheet(out/(name+'_patterns.csv'),[dict(code=x,**bank[x],multiplicity=counts[x]) for x in sorted(bank)])
    for lim,name in [(4,'opt'),(4,'all'),(5,'all')]:
        ee.LIMIT=lim
        ee.search.cache_clear()
        index=ee.search('')
        record=fit(index,banks[name],comparisons=(name=='opt' or lim==5))
        key=name+str(lim)
        report[key]=record
        print(key,{k:v for k,v in record.items() if k not in ('history','models','random_queries')},record['models'][:3],flush=True)
        del index
    dump(out/'search.json',report)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=ROOT/'results')
    run(p.parse_args().out)
