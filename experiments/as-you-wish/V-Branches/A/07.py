from mixed import *
from hypotheses import UP
score=get_score()
assert np.isfinite(score).all()
p,q,_=np.load('p.npy')
back=np.zeros_like(q)
for w,ids in enumerate(LEGAL):
    a=np.array([variants(prior_self(T[w],KEYS[k]))[-1] for k in ids])
    v=np.broadcast_to(T[w],a.shape)
    for _ in range(5):
        v=np.take_along_axis(np.column_stack([v[:,d].min(1) for d in DN]),a,1)
    m=v==v.max(0)
    back[:,ids]+=(m/m.sum(0)).T/len(T)
np.save('reverse.npy',back)
rows=[]
for label,st in [('two',[x for x in X if x.bit_count()==2]),('x3',[3])]:
    for truth,prob in [('random',p),('original',q),('reverse',back),('mixed',np.load('unknown.npy'))]:
        mu=(prob[st]*score[st]).sum()/len(st)
        var=(prob[st]*(score[st]-mu)**2).sum()/len(st)
        rows.append([label,truth,1088*mu,np.sqrt(1088*var)])
write(7,'design teacher mean_llr sd_llr',rows)
