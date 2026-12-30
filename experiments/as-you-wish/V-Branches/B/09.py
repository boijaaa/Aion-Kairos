from base import *
from collections import Counter
A=np.load('08.npy')
rng=np.random.default_rng(909)
dist=[sum((Counter(A[3,:,x])-Counter(A[4,:,x])).values()) for x in X]
best=int(np.argmax(dist))
report('09_state','start half_L1 tv',[[x,d,d/68] for x,d in enumerate(dist)])
# Draw synthetic public data from its marginal without retaining world IDs.
records=sorted(set((x,int(key)) for x in X for key in A[:,:,x].flat))
hist=[Counter((x,int(row[x])) for row in panel for x in X) for panel in A]
P=np.array([[h[k]/68 for k in records] for h in hist])
L=np.log(.99*P+.01/len(KEYS))
runs=2000
rows=[]
for name in ('uniform','focus'):
    px=np.full(16,1/16)
    if name=='focus':px/=2;px[best]+=.5
    Q=P*np.array([px[x] for x,_ in records])
    assert np.allclose(Q.sum(1),1)
    for n in (16,64,128,256,512):
        correct=[]
        for i,q in enumerate(Q):
            sample=rng.choice(len(q),size=(runs,n),p=q)
            ll=np.column_stack([l[sample].sum(1) for l in L])
            won=(ll>=ll.max(1,keepdims=True)-1e-8)
            correct.append((won[:,i]/won.sum(1)).mean())
        rows.append([name,best,runs,n,*correct,np.mean(correct)])
report('09','design focus_state runs n acc1 acc2 acc3 acc4 acc5 macro',rows)
