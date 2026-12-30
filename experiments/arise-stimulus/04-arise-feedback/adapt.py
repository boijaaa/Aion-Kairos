"""Further feedback without a rule identifier or change signal for the learner."""
from study import *
from collections import deque
import copy
class Rolling:
    def __init__(self,shortlist):
        self.options=np.column_stack([np.full(S,NONE),shortlist])
        self.explore=deque(maxlen=4)
        self.trials=deque(maxlen=4)
    def ask(self,context,u):
        return self.options[context,u]
    def revise(self,s,q,b,r,y):
        self.explore.append((s,q,b,r,y))
        self.ranks=learn.first(*(np.concatenate(v) for v in zip(*self.explore)))[0]
    def update(self,s,q,y):
        self.trials.append((s,q,y))
        z,p,x=(np.concatenate(v) for v in zip(*self.trials))
        code=z*(Q+1)+p
        count=np.bincount(code,minlength=S*(Q+1)).reshape(S,-1)
        score=np.bincount(code,weights=x,minlength=S*(Q+1)).reshape(S,-1)
        v=np.where(count>0,score/np.maximum(1,count),-1)
        rankings=np.argsort(-np.take_along_axis(v,self.options,axis=1),axis=1,kind='stable')
        self.choice=self.options[np.arange(S),rankings[:,0]]
        self.best=self.options[np.arange(S),np.where(rankings[:,0]==0,rankings[:,1],rankings[:,0])]
    def record(self):
        return self.ranks,self.choice,self.best
def period(agent,key,rng,prior,after,offset=8000):
    # Only the simulator knows the source schedule. Each session is a run of unrelated profiles.
    rewards=[]
    for start,n in [(0,4800),(4800,3200)]:
        n0=min(n,max(0,offset-start))
        source=np.r_[rng.choice(prior,n0),np.full(n-n0,after,dtype=int)]
        a=Batch(rng,source,n,True)
        s=a.s
        q=agent.ask(s,rng.integers(6,size=n))
        b=obtain(a.top,key[q])
        if start==0:r=rng.integers(5,size=n)
        else:r=agent.ranks[s,q,b]
        y=a.reward(r)
        if start==0:agent.revise(s,q,b,r,y)
        else:agent.update(s,q,y)
        rewards.append(y[n0:])
    return np.concatenate(rewards)
def point(agent,t,key,seed,j,block,seen,hit):
    s=t.s
    ranks,choice,best=agent.record()
    q=choice[s]
    given=q!=NONE
    shuffled=q.copy()
    rng=np.random.default_rng([seed,j,block+1,81])
    shuffled[given]=rng.permutation(q[given])
    forced=best[s]
    time=np.where(np.random.default_rng([seed,j,block+1,880]).permutation(given),forced,NONE)
    assert (time!=NONE).sum()==given.sum()
    pick=ranks[s,NONE,0]
    base=t.wrong(pick)
    def fx(a):
        b=obtain(t.top,key[a])
        return ranks[s,a,b]
    actual=fx(q)
    pre=dict(seed=seed,rule=IDS[j],block=block,feedback=seen,explore_right=hit,
             time_hits=8*len(s)-int(np.bitwise_count(t.wrong(fx(time))).sum()),
             request_ids=" ".join(str(key[k]) for k in choice),
             request_by_state=" ".join(str(int(u)) for u in np.bincount(s[given],minlength=S)),
             responses=" ".join(str(ranks[k,choice[k],0]+1)+"/"+str(ranks[k,choice[k],1]+1) for k in range(S)),
             mixed_hits=8*len(s)-int(np.bitwise_count(t.wrong(fx(shuffled))).sum()),
             always_hits=8*len(s)-int(np.bitwise_count(t.wrong(fx(forced))).sum()))
    return stats(pre,actual,q,t.wrong(actual),pick,base)
def one_seed(seed):
    m=json.loads((LOG/'policies'/f'{8200+seed%10}_56.json').read_text())[0]
    key=np.asarray(m['key'])
    short=np.asarray(m['races'][1]['anon'])[:,1:]
    assert short.shape==(5,5)
    init=Rolling(short)
    warm=np.random.default_rng([seed,122]);prior=np.arange(4)
    for i in range(6):period(init,key,warm,prior,0)
    rows=[]
    for j in range(4,28):
        agent=copy.deepcopy(init)
        t=Batch(np.random.default_rng([seed,j,25]),[j],2400,True)
        rng=np.random.default_rng([seed,j,26])
        offset=int(rng.integers(1600,6401))
        seen=hit=0
        rows.append(point(agent,t,key,seed,j,-1,seen,hit))
        for block in range(13):
            y=period(agent,key,rng,prior,j,offset if block==0 else 0)
            seen+=len(y);hit+=int(y.sum())
            if block in (0,1,4,8,12):rows.append(point(agent,t,key,seed,j,block,seen,hit))
        assert seen==104000-offset
    return rows
def main(workers=3):
    init_cache()
    with cf.ProcessPoolExecutor(max_workers=workers) as ex:
        rows=[r for part in ex.map(one_seed,range(8200,8210)) for r in part]
        rep=[r for part in ex.map(one_seed,range(8500,8510)) for r in part]
    write('rolling',rows)
    write('replication',rep)
    for mainset in (True,False):
        for b in [-1,0,1,4,8,12]:
            z=[r for r in rows if (r['rule'] in ('5','6'))==mainset and r['block']==b]
            tot=lambda k:sum(int(r[k]) for r in z)
            print('main' if mainset else 'novel',b,tot('feedback')/len(z),tot('ask'),tot('n'),tot('right')/tot('n8'),tot('net')/tot('n8'),tot('mixed_hits')/tot('n8'),tot('always_hits')/tot('n8'))
if __name__=='__main__':main(int(sys.argv[1]) if len(sys.argv)>1 else 3)
