"""Two opaque calls. No formula, proof state, task identity, stage or target."""
from random import Random
from components.learner import train,freeze,emit
class Allocator:
    def __init__(self,seed,random_only):
        self.r=Random(3109750+seed)
        self.record=[]
        self.random_only=random_only
    def pick(self):
        f=freeze(train(2,self.record[-12:]),2,.8)
        explore=self.r.random()<.35
        a=emit({} if explore or self.random_only else f,(),self.r.random(),2)
        return a
    def receive(self,a,observed_change):
        self.record.append(((),a,observed_change))
