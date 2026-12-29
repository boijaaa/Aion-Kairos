"""Unsupervised sensor selection. Inputs are ONLY anonymous integer replies.
No site labels, history records, dynamics or evaluator imports. NumPy only."""
import numpy as np

def canonical(x):
    values,inverse,counts=np.unique(x,axis=0,return_inverse=True,return_counts=True)
    inverse=inverse.reshape(-1)
    _,first,labels=np.unique(inverse,return_index=True,return_inverse=True)
    renumber=np.argsort(np.argsort(first))
    return renumber[labels],values,counts,inverse

def groups(x):
    # Repeated measurements of the same partition have one vote.
    seen=set();raw=set()
    for m in range(x.shape[2]):
        for a in range(x.shape[1]):
            val=x[:,a,m,:]
            key=val.tobytes()
            if key in raw:continue
            raw.add(key)
            c,v,n,z=canonical(val)
            key=c.tobytes()
            if len(v)<2 or key in seen:continue
            seen.add(key)
            yield a,m,v,n,z

def split(counts,weights):
    # Optimal 2-way split of categories for a continuous target.
    order=np.argsort(weights,kind='stable')
    n=counts[order].cumsum()
    s=(counts[order]*weights[order]).cumsum()
    loss=(s[:-1]**2/n[:-1]+(s[-1]-s[:-1])**2/(n[-1]-n[:-1]))
    k=1+int(loss.argmax())
    tail,body=order[:k],order[k:]
    if counts[tail].sum()>counts[body].sum():tail,body=body,tail
    return tail,body

def discover(x):
    qs=list(groups(x))
    if not qs:return [],0,0
    mat=np.column_stack([np.eye(len(v))[z] for a,m,v,n,z in qs])
    mat-=mat.mean(axis=0)
    mid=np.concatenate([np.full(len(v),m) for a,m,v,n,z in qs])
    gram=mat.T @ mat/len(mat)
    # Common variation across distinct gauges, ignoring within-gauge correlation.
    gram[mid[:,None]==mid[None,:]]=0
    val,vec=np.linalg.eigh(gram)
    w=vec[:,-1].copy()
    if w[np.argmax(abs(w))]<0:w=-w
    y=mat @ w
    zscore=(y-y.mean())/max(float(y.std()),1e-12)
    pool=[];pos=0
    for a,m,v,n,z in qs:
        weights=w[pos:pos+len(v)];pos+=len(v)
        tail,body=split(n,weights)
        hit=np.isin(z,tail)
        sign=int(zscore[hit].mean()>zscore[~hit].mean())
        strength=float(np.average(weights[tail],weights=n[tail])-np.average(weights[body],weights=n[body]))
        pool.append((dict(a=a,m=m,hit=v[tail].tolist(),seen=v.tolist(),vote=sign,
                         weight=round(abs(strength),8)),hit))
    # Keep the more strongly loaded group, separating at the largest gap.
    pool.sort(key=lambda p:-p[0]['weight'])
    gaps=np.diff([p[0]['weight'] for p in pool]+[0])
    pool=pool[:1+int(gaps.argmin())]
    # Greedy coverage of as-yet-unassigned training examples, then weight.
    free=np.ones(len(x),dtype=bool)
    rules=[]
    while pool:
        k=max(range(len(pool)),key=lambda k:(int((pool[k][1]&free).sum()),pool[k][0]['weight']))
        item,hit=pool.pop(k)
        rules.append(item)
        free &= ~hit
    return rules,len(qs),round(float(val[-1]),8)

def decide(rules,read,limit=None):
    for i,q in enumerate(rules[:limit],1):
        reply=read(q['a'],q['m'])
        if reply in q['hit']:return q['vote'],i
    return -1,len(rules[:limit])

def plan(trials):
    """trials[u] is a blinded N x button x meter x two-readings array.
    Neither timestamps nor labels are provided. Select a reference window,
    then apply its rules at other windows. Cover new examples greedily."""
    fitted=[discover(x) for x in trials]
    winner=max(range(len(trials)),key=lambda u:fitted[u][2])
    rules=fitted[winner][0]
    candidates=[]
    for u,x in enumerate(trials):
        for q in rules:
            vals=x[:,q['a'],q['m']]
            hit=np.zeros(len(x),bool)
            for v in q['hit']:hit |= np.all(vals==v,axis=1)
            candidates.append((u,q,hit))
    free=np.ones(len(trials[0]),bool)
    steps=[]
    while candidates:
        gains=[int((c[2]&free).sum()) for c in candidates]
        j=int(np.argmax(gains))
        if not gains[j]:break
        u,q,hit=candidates.pop(j)
        steps.append(dict(u=u,**q,gain=gains[j]))
        free &= ~hit
    return dict(ref=winner,quality=[r[2] for r in fitted],rules=rules,steps=steps,
                unresolved=int(free.sum()))

def ask(steps,read):
    # No episode index, task formula or readings of unrequested instruments.
    for i,q in enumerate(steps,1):
        pair=read(q['u'],q['a'],q['m'])
        if pair in q['hit']:return q['vote'],i
    return -1,len(steps)
