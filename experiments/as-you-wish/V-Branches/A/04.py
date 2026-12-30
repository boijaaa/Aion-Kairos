from sampling import *
p=np.load('p.npy')[0]; q=np.load('unknown.npy')
rng=np.random.default_rng(4104)
rows=[]
for design,states in [('all',list(X)),('one',[x for x in X if x.bit_count()==1]),('two',[x for x in X if x.bit_count()==2])]:
    a,b=llr_samples(p,q,states,1088,2000,rng)
    rows.append([design,2000,(a>0).sum(),(b>0).sum(),((a<=0).mean()+(b>0).mean())/2])
write(4,'design repetitions false_positive true_positive balanced_accuracy',rows)
