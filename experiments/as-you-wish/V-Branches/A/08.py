from mixed import *
from sampling import llr_samples
p=np.load('p.npy')[0]
score=get_score()
pub=per_order()
assert np.allclose(pub.mean(0),np.load('unknown.npy'))
rng=np.random.default_rng(4108)
rows=[]
for label,st in [('two',[x for x in X if x.bit_count()==2]),('x3',[3])]:
    val,idx=np.unique(score[st].ravel(),return_inverse=True)
    def draw(prob,n):
        cdf=np.bincount(idx,weights=prob[st].ravel()/len(st)).cumsum()
        cdf[-1]=1
        return np.concatenate([val[cdf.searchsorted(rng.random((100,1088)),side='right')].sum(1) for _ in range(n//100)])
    cut=np.sort(draw(p,10000))[9500]
    for order,q in zip(orders,pub):
        sample=draw(q,2000)
        mean=1088*(score[st]*q[st]).sum()/len(st)
        rows.append([label,''.join(map(str,order)),cut,mean,len(sample),(sample>cut).mean()])
write(8,'design order cut mean_llr repetitions detection',rows)
for label in ['two','x3']:
    r=np.array([row[3:] for row in rows if row[0]==label])
    print(label,r.min(0),r.mean(0),r.max(0))
