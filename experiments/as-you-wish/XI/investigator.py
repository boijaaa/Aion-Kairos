"""Anonymous forecast recalibration. No task name, period counter, decision threshold or gate index."""
import numpy as np
class Investigator:
    def __init__(self,n,window=4,hold=3):
        self.log=[[] for _ in range(n)]
        self.pending={}
        self.replacement={}
        self.window=window
        self.hold=hold
    def observe(self,values):
        events=[];candidates=[]
        for j,(a,y) in enumerate(values):
            if not np.isfinite(y) or j in self.replacement:continue
            h=self.log[j]
            if j in self.pending:
                alt,results=self.pending[j]
                results.append((y-alt)**2 < (y-a)**2)
                if len(results)==self.hold:
                    if all(results):
                        self.replacement[j]=alt
                        events.append((j,'adopt',alt))
                    else: events.append((j,'reject',alt))
                    del self.pending[j]
                    h.clear()
                continue
            h.append((a,y))
            if len(h)<self.window:continue
            x,z=np.array(h[-self.window:]).T
            if not (np.all(z<x) or np.all(z>x)):continue
            alt=z.mean()
            gain=((z-x)**2-(z-alt)**2).mean()
            if gain>0:candidates.append((gain,j,alt))
        if candidates:
            _,j,alt=max(candidates)
            self.pending[j]=(alt,[])
            events.append((j,'test',alt))
        return events
