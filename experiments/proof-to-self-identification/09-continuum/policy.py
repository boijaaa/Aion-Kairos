"""No experiment names, clock, proof status, channel meanings or labels."""
from random import Random
import numpy as np
from components import evolve, learner, discover, search

def blank():
    return dict(g=[0,0],mask=0,buttons=[0,0],rule=dict(cols=[0],table=[0,0]))

def choose_byte(seed,cost,base,steps):
    def observe(g):
        return min(cost[a] for a in (0,base,*g))
    g,log=evolve.evolve(seed,observe,steps=steps)
    return int(min((0,base,*g),key=cost.__getitem__))

class Policy:
    def __init__(self,seed,width,ports,k=4,steps=128):
        self.r=Random(seed)
        self.ports=ports
        self.width=width
        self.k=k
        self.steps=steps
        self.m=blank()
        self.history=[]
        self.prev=()
        self.last=()
        self.log=[]

    def distribution(self):
        # Predict performance of each legal edit given past edit and
        # aggregate error. A data-dependent 2-way partition of losses.
        if len(self.history)<6:return {}
        y=np.asarray([v for a,v in self.history])
        levels,z,n=np.unique(y,return_counts=True,return_inverse=True)
        if len(levels)<2:return {}
        s,_=discover.split(n,levels)
        ctx=np.isin(z,s).astype(int)
        triples=[]
        for i in range(1,len(y)):
            t=(self.history[i-1][0],int(ctx[i-1]))
            triples.append((t,self.history[i][0],float(y[i])))
        self.prev=(self.history[-1][0],int(ctx[-1]))
        return learner.freeze(learner.train(6,triples),6,1.2)

    def propose(self,kind):
        m=self.m
        if kind==0:return dict(m)
        if kind in (1,2,3):
            q=m['mask']^(1<<self.r.randrange(self.width))
        else:q=m['mask']
        a,b=m['buttons']
        if kind in (2,4):
            a,b=(self.r.randrange(self.ports) for _ in range(2))
        if kind==3:a=b=0
        if kind==5:
            a,b=(self.r.randrange(self.ports) for _ in range(2))
            q=0
        return dict(m,mask=q,buttons=[a,b])

    def improve(self,access,ntry=4):
        options=[self.m]
        kinds=[-1]
        r=self.r
        probs=self.distribution()
        for _ in range(ntry):
            kind=learner.emit(probs if r.random()>.5 else {},self.prev,r.random(),6)
            p=self.propose(kind)
            forced=[r.randrange(256),r.randrange(256)]
            if p['g'][0]!=p['g'][1] and r.random()<.55:forced=p['g']
            x,v,cost=access.sample(p,forced)
            rule=search.learn_rule(x,v,cost,self.k)
            cand=dict(p,rule=rule)
            bank=access.quote(cand)
            pair=[choose_byte(r.getrandbits(32),bank[i],p['g'][i],self.steps) for i in (0,1)]
            options.append(dict(cand,g=pair));kinds.append(kind)
        prices=access.test(options)
        win=int(np.argmin(prices))
        self.history.extend(zip(kinds[1:],prices[1:]))
        self.m=options[win]
        self.log.append(dict(edit=kinds[win],before=prices[0],after=prices[win],edits=kinds,prices=prices,program=self.m))
        return self.m
