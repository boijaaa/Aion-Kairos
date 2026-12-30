from experiment import *
E=worlds(range(300),[1]*300)
W=np.vstack([np.zeros(6)]+[r[4] for r in json.load(open('learning.json'))])
w,h=simulate(E,W)
mass=w[:,:,:120].reshape(300,len(W),30,4).sum(-1)
a=np.where(mass.max(-1)>=.9,mass.argmax(-1),-1)
hit=(a>=0)&E[4][np.arange(300)[:,None],a]
loss=((.1+.8*(w@E[0])-E[3][:,None,:])**2).mean((0,2))
for j in range(len(W)):print(j,hit[:,j].sum(),((a[:,j]>=0)&~hit[:,j]).sum(),loss[j])
r=list(csv.DictReader(open('results.csv')))
for b in [6,12,24]:
 def x(m):return np.array([int(t['hit']) for t in r if t['mode']==m and t['roots']=='1' and int(t['budget'])==b])
 if b==12:assert np.array_equal(x('learned'),hit[:,-1])
 d=x('learned')-x('random')
 print(b,np.quantile(np.random.default_rng(22).choice(d,(5000,300)).mean(1),[.025,.975]))
