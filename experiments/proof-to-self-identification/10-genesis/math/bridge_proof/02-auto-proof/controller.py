"""No task names, target formula, target size, concrete counterexamples, or cost
function are supplied to this search controller. Its callbacks expose codes,
one answer at a time and an equivalence query. The design of the controller
(including the lower-bound strategy) is supplied, not learned.
"""
from functools import lru_cache
from vendor.aion import bits as ak
from vendor.epistemic import engine as ee

@lru_cache(None)
def bank(limit):
    ee.LIMIT=limit
    ee.search.cache_clear()
    return ee.search('')

def pairs(obs):
    # A one-bit change in the raw feature vector that reverses the label
    # proves that every correct formula must read this bit.
    found={}
    for q in sorted(obs):
        if obs[q]['bit']:
            for i in range(ee.N):
                p=q^(1<<i)
                if p in obs and not obs[p]['bit']:
                    found.setdefault(i,[q,p])
    return found

def run(pool, ask, challenge, *, start, resources=None, audit=True, more=None, report=None):
    pool=set(pool)
    if resources is None: resources=ee.N-1  # largest possible bound from distinct input bits
    limit=start
    obs={}
    log=[]
    rounds=[]
    steps=0
    trial=None
    def event(action,**fields):
        log.append(dict(action=action,**fields))
        if report is not None: report(log[-1])
    def finish(status,**data):
        return dict(start=start,status=status,limit=limit,levels=rounds,
                    records=log,observations=[obs[q] for q in sorted(obs)],
                    evidence=pairs(obs),**data)
    def see(row,how,active,b):
        nonlocal steps
        q=row['code']
        if q in obs:
            if row['bit']==obs[q]['bit']:
                raise RuntimeError('repeat, consistent counterexample')
            event('collision',first=obs[q],second=row)
            return None
        pool.add(q)
        obs[q]=row
        steps+=1
        after=ak.keep(active,q,row['bit'])
        event(how,limit=b,code=q,bit=row['bit'],before=active.bit_count(),
              after=after.bit_count(),essential=len(pairs(obs)))
        return after
    def complete_witnesses(active,b):
        # Prefer neighboring questions that can expose an essential input.
        # The choice depends on acquired labels, never on hidden ones.
        while True:
            proved=pairs(obs)
            options=[]
            for q in pool-set(obs):
                a=[q^(1<<i) for i in range(ee.N) if i not in proved
                   and q^(1<<i) in obs]
                if a: options.append((sum(obs[x]['bit'] for x in a),len(a),-q))
            if not options: return active
            q=-max(options)[2]
            active=see(ask(q),'neighbor',active,b)
            if active is None: raise RuntimeError('pool duplicate')
    def widen():
        if more is None: return False
        extra=more()
        if extra is None: return False
        width,codes=extra
        prior=len(pool)
        pool.update(codes)
        event('widen_questions',width=width,added=len(pool)-prior)
        return True
    while True:
        if limit>resources:
            return finish('resource_limit',needed=limit)
        index=bank(limit)
        ak.M=index.mask
        active=index.consistent(list(obs),[e['bit'] for e in obs.values()])
        rounds.append(limit)
        event('open',limit=limit,total=len(index.items),after=active.bit_count(),
              retained=len(obs))
        while active:
            ak.Q=sorted(pool)
            if any(ak.balance(active,q) for q in pool-set(obs)):
                q=ak.choose(active,steps%2,(True,True),obs)
                active=see(ask(q),'split',active,limit)
                continue
            # Stopping on unanimity is allowed only in the explicit ablation.
            column,expr,gates=index.items[next(ak.members(active))]
            trial=dict(expression=expr,gates=gates,left=active.bit_count(),column=hex(column))
            event('consensus',**trial)
            if not audit: return finish('unverified',candidate=trial)
            ce=challenge(expr,column,len([r for r in log if r['action']=='consensus']))
            if ce is None:
                event('universal_check',result='unsat')
                # Only after correctness is established, seek a matching
                # lower bound. These labels are included in the cost trace.
                while len(pairs(obs))-1<gates:
                    active=complete_witnesses(active,limit)
                    if len(pairs(obs))-1>=gates or not widen(): break
                if not active: raise RuntimeError('proof vs. finite oracle')
                lb=max(0,len(pairs(obs))-1)
                if lb>gates: raise RuntimeError('inconsistent lower bound')
                return finish('proved_minimal' if lb==gates else 'proved_only',
                              candidate=trial,lower=lb)
            if ((column>>ce['code'])&1)==ce['bit']:
                raise RuntimeError('verifier returned a non-counterexample')
            event('universal_check',result='sat',witness=ce)
            active=see(ce,'counterexample',active,limit)
            if active is None: return finish('collision')
        event('empty',limit=limit)
        while True:
            complete_witnesses(active,limit)
            if len(pairs(obs))-1>limit or not widen(): break
        # A reversed comparable pair refutes every AND/OR expression, even
        # with unbounded size. The upstream checker detects this obstruction.
        keys=list(obs)
        failures=list(ee.failures(keys,[obs[q]['bit'] for q in keys]))
        if failures and failures[-1]:
            return finish('basis_obstruction',example=list(next(iter(failures[-1].values()))[1]))
        lb=max(0,len(pairs(obs))-1)
        if lb<=limit: return finish('insufficient_evidence',lower=lb)
        event('raise_from_witnesses',old=limit,new=lb,
              distinct_inputs=len(pairs(obs)),witnesses=pairs(obs))
        limit=lb
