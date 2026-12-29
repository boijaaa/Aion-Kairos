"""No circuit code, problem data, threshold, size target or checker imports.
Only feedback to this search is one nonnegative number per edited byte set."""
from random import Random

def evolve(seed,observe,initial=(),steps=2048,prefer_short=True):
    g=Random(seed)
    current=tuple(initial)
    loss=observe(current)
    trace=[(0,current,loss)]
    for step in range(1,steps+1):
        nxt=set(current)
        op=g.randrange(3)
        if op!=0 and nxt: nxt.remove(g.choice(sorted(nxt)))
        if op!=1: nxt.add(g.randrange(256))
        option=tuple(sorted(nxt))
        # No feedback about *which* problem failed or which byte helped.
        new=observe(option)
        if new<loss or (prefer_short and new==loss and len(option)<len(current)):
            current=option
            loss=new
            trace.append((step,current,loss))
    return current,trace
