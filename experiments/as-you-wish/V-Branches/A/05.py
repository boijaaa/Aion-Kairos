from sampling import *
p=np.load('p.npy')[0]; q=np.load('unknown.npy')
rng=np.random.default_rng(4105)
rows=[]
for design,states in [('all',list(X)),('one',[x for x in X if x.bit_count()==1]),('two',[x for x in X if x.bit_count()==2])]:
    a,b=llr_samples(p,q,states,1088,6000,rng)
    cut=np.sort(a[:4000])[3800]
    rows.append([design,cut,2000,(a[4000:]>cut).sum(),(b[4000:]>cut).sum(),(b[4000:]>0).sum()])
write(5,'design cut repetitions false_positive true_positive true_positive_at_zero',rows)
