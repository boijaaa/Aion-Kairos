"""Extra stress test with no prefer-first/last signal. Score distributions, not exact tuples."""
from experiment import *
from hypotheses import prior_self,self_moves
def run_stress():
    names=['uniform']+[f'{op}{i}_{direction}' for op in ('min','max') for i in range(1,6) for direction in ('down','up')]
    # P(public dossier|state,criterion), marginalizing the hidden world.
    P=np.zeros((len(names),16,len(KEYS)))
    rng=np.random.default_rng(20261230)
    teachers=[0,names.index('min5_down'),names.index('min5_up')]
    samples=np.empty((len(teachers),20,68,16),dtype=np.int32)
    for w,t in enumerate(T):
        ids=np.array(LEGAL[w])
        actions=np.array([self_moves(prior_self(t,KEYS[j])) for j in ids])
        masks=[np.ones_like(actions)]
        for fn in [np.minimum,np.maximum]:
            v=np.broadcast_to(t,actions.shape)
            for n in range(5):
                v=np.take_along_axis(np.column_stack([fn.reduce(v[:,dn],axis=1) for dn in DN]),actions,axis=1)
                for a in [1-v,v]:
                    masks.append((a==a.max(axis=0)).astype(int))
        for k,m in enumerate(masks):
            P[k][:,ids]+=(m/m.sum(axis=0)).T/68
            if k in teachers:
                for x in X:
                    samples[teachers.index(k),:,w,x]=rng.choice(ids[m[:,x]==1],20)
    assert np.allclose(P.sum(axis=2),1)
    scores=np.log(.99*P+.01/len(KEYS))
    # The hidden labels are used only to assign folds and tally results.
    rows=[]
    for i,label in enumerate(teachers):
        for rep in range(20):
            ll=scores[:,np.arange(16),samples[i,rep]].sum(axis=2)
            for fam in sorted(set(F)):
                a=ll[:,np.array(F)!=fam].sum(axis=1)
                ties=np.flatnonzero(a>=max(a)-1e-8)
                rows.append([names[label],rep,fam,names[ties[0]],' '.join(names[j] for j in ties)])
    save('hidden_order.csv','teacher repetition family selected tied',rows)
    for j in teachers:
        print(names[j],Counter(r[3] for r in rows if r[0]==names[j]))
if __name__=='__main__':run_stress()
