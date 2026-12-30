"""Run matched bandit experiments. All outcome feedback is on-policy, one trial at a time in batches."""
from arena import *
import csv,json
import concurrent.futures as cf
import hashlib
from methods import S,SIZES
LOG=P/'logs';LOG.mkdir(exist_ok=True)
def write_to(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def write(name,rows):write_to(LOG/(name+'.csv'),rows)
def read(name):
    with (LOG/(name+'.csv')).open(encoding='utf-8-sig',newline='') as fp:return list(csv.DictReader(fp))
def dump(raw):return json.dumps(raw,default=lambda x:x.tolist(),ensure_ascii=False,separators=(',',':'))
def mix(vec,group,rng):
    new=np.empty_like(vec)
    for k in np.unique(group):
        ids=np.flatnonzero(group==k)
        new[ids]=rng.permutation(vec[ids])
    return new
def sample_log(stage,s,q,b,r,y):
    return [dict(stage=stage,index=i,state=s[i]+1,anon_request=q[i],reply=b[i] if q[i]!=NONE else '',rank=r[i]+1,reward=y[i]) for i in range(120)]
def learn_model(seed,train,do_mix=False,trail=False):
    # The physical-to-anonymous mapping is never passed to the learner.
    key=np.r_[np.random.default_rng([seed,100]).permutation(Q),NONE]
    sub=np.random.default_rng([seed,101]);races=[];log=[]
    for stage,n_trials in enumerate(SIZES):
        rng=np.random.default_rng([seed,stage,102])
        batch=Batch(rng,train,n_trials)
        s=batch.s
        if stage==0:
            q=rng.integers(Q+1,size=len(s))
        else:
            tmp=np.column_stack((np.full(S,NONE),menu))
            q=tmp[s,rng.integers(tmp.shape[1],size=len(s))]
        b=obtain(batch.top,key[q])
        if stage==0:r=rng.integers(5,size=len(s))
        else:r=ranks[s,q,b]
        y=batch.reward(r)
        if do_mix:y=mix(y,s*5+r if stage==0 else s,sub)
        if trail:log.extend(sample_log(stage,s,q,b,r,y))
        if stage==0:
            ranks,menu,rate,counts,hits=learn.first(s,q,b,r,y)
            popular=np.bincount(s).argmax()
            if trail:
                np.savez_compressed(LOG/'train_initial.npz',counts=counts.astype(np.int32),hits=hits.astype(np.int32),key=key)
        else:
            if stage==3:best=menu[:,0].copy()
            menu,which,c,h=learn.race(s,q,y,menu,[None,5,1,0][stage])
            races.append(dict(stage=stage,anon=which,trials=c,hits=h))
        del batch
    if trail:write('train_example',log)
    return dict(key=key,ranks=ranks,choice=menu,best=best,rate=rate,races=races,common=int(best[popular]))
def choose(m,s,q,top,rng=None):
    b=obtain(top,m['key'][q])
    if rng is not None:b=mix(b,q+481*s,rng)
    return m['ranks'][s,q,b],b
def stats(pre,action,q,wrong,solo,reference):
    fix=np.bitwise_count(reference & ~wrong).sum()
    loss=np.bitwise_count(~reference & wrong).sum()
    delta=np.bitwise_count(reference).astype(int)-np.bitwise_count(wrong).astype(int)
    assert int(fix)-int(loss)==delta.sum()
    return dict(**pre,n=len(wrong),ask=np.count_nonzero(q!=NONE),changes=np.count_nonzero(action!=solo),
                n8=len(wrong)*8,right=len(wrong)*8-np.bitwise_count(wrong).sum(dtype=int),
                fix=fix,broken=loss,net=delta.sum(),better=np.count_nonzero(delta>0),worse=np.count_nonzero(delta<0))
def label(q):
    if q==NONE:return 'silent'
    return '/'.join(map(str,QUEST[q]))
def test(model,noise,seed,split,ctx,ids,save=False):
    # Counterfactual controls act on exactly the same test episodes.
    rng=np.random.default_rng([seed,{'main':31,'same':32,'novel':33,'split':34}[ctx]])
    t=Batch(rng,ids,len(ids)*2400,True)
    top=t.top;s=t.s
    i=np.arange(len(s))
    none=np.full(len(s),NONE)
    solo=model['ranks'][s,NONE,0]
    ref=t.wrong(solo)
    q=model['choice'][s]; asked=q!=NONE; best=model['best'][s]
    random_times=rng.permutation(asked)
    swap=q.copy();swap[asked]=rng.permutation(q[asked])
    rotated=rng.permutation(q)
    choices=dict(solo=none,first=none,learned=q,always=best,time=np.where(random_times,best,NONE),kind=swap,
        both=rotated,uniform=np.where(asked,rng.integers(Q,size=len(s)),NONE),
        common=np.where(asked,model['common'],NONE),mix_answer=q,sham=noise['choice'][s])
    for k in ['time','kind','both','uniform','common','mix_answer']:
        assert (choices[k]!=NONE).sum()==asked.sum()
    for k in ['kind','both']:assert np.array_equal(np.sort(q),np.sort(choices[k]))
    rows=[];per=[];timing=[];traces=[]
    meta=dict(context=ctx,held=split,seed=seed)
    for mode,act in choices.items():
        m=noise if mode=='sham' else model
        action,b=choose(m,s,act,top,rng if mode=='mix_answer' else None)
        if mode=='first':action=np.zeros_like(s)
        err=t.wrong(action)
        pre=dict(**meta,mode=mode)
        rows.append(stats(pre,action,act,err,solo,ref))
        for k in ids:
            z=t.kind==k
            per.append(stats(dict(**pre,rule=IDS[k]),action[z],act[z],err[z],solo[z],ref[z]))
        if mode=='learned':
            allerr=np.bitwise_count((HM[top]^t.truth[:,None])&(~t.mask[:,None]))
            potential=(allerr.min(1)<np.bitwise_count(ref))
            for j in range(S):
                z=s==j
                phys=m['key'][m['best'][j]]
                sub=stats(dict(**meta,ties=j+1,proposed=label(phys),ask_state=int(m['choice'][j]!=NONE),
                    solo_rank=m['ranks'][j,NONE,0]+1,if_no=m['ranks'][j,m['best'][j],0]+1,
                    if_yes=m['ranks'][j,m['best'][j],1]+1,room=potential[z].sum(),
                    ask_room=(asked[z]&potential[z]).sum()),action[z],act[z],err[z],solo[z],ref[z])
                timing.append(sub)
            if save:
                for ix in range(len(s)):
                    quest=m['key'][q[ix]]
                    traces.append(dict(row=ix,rule=IDS[t.kind[ix]],perm=t.perm[ix],mask=t.mask[ix],
                        candidates=' '.join(map(str,t.top[ix])),ties=s[ix]+1,anonymous=q[ix],
                        question=label(quest),reply=b[ix] if quest!=NONE else '',alone=solo[ix]+1,
                        selected=action[ix]+1,alone_error_mask=ref[ix],new_error_mask=err[ix]))
    if save:write('test_example',traces)
    return rows,per,timing
def one(job):
    seed,split,main=job
    ids=[int(k)-1 for k in split];train=[j for j in range(6) if j not in ids]
    save=main and seed==8200
    m=learn_model(seed,train,False,save)
    noise=learn_model(seed,train,True,False)
    # No test data have been constructed yet.
    snapshots=dump([m,noise])
    frozen=hashlib.sha256(snapshots.encode()).hexdigest()
    f=LOG/'policies';f.mkdir(exist_ok=True)
    (f/('%s_%s.json'%(seed,split))).write_text(snapshots,encoding='utf-8')
    rows=[];per=[];timing=[]
    schedule=[('main',ids),('same',train),('novel',list(range(6,len(IDS))))] if main else [('split',ids)]
    for ctx,sub in schedule:
        a,b,c=test(m,noise,seed,split,ctx,sub,save and ctx=='main')
        rows+=a;per+=b;timing+=c
    assert hashlib.sha256(dump([m,noise]).encode()).hexdigest()==frozen
    return rows,per,timing,dict(seed=seed,split=split,snapshot=frozen)
def main(workers=3):
    init_cache()
    jobs=[(s,'56',True) for s in range(8200,8210)]
    jobs+=[(s,str(a)+str(b),False) for a,b in combinations(range(1,7),2) for s in range(8300,8303)]
    rows=[];per=[];timing=[];frozen=[]
    with cf.ProcessPoolExecutor(max_workers=workers) as ex:
        for job,(a,b,c,d) in zip(jobs,ex.map(one,jobs)):
            rows+=a;per+=b;timing+=c;frozen.append(d)
            print(job,[(r['context'],r['ask'],r['net']) for r in a if r['mode']=='learned'],flush=True)
    write('runs',rows);write('by_rule',per);write('timing',timing);write('freeze',frozen)
if __name__=='__main__':main(int(sys.argv[1]) if len(sys.argv)>1 else 3)
