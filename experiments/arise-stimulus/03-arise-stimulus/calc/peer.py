"""No attendance records, labels or split are parameters. Hypotheticals only."""
import numpy as np
def properties(tables):
    # (batch,5,16) of the requester's proposed rules on all possible profiles
    assert tables.shape[1:]==(5,16)
    flips=np.zeros_like(tables,dtype=bool)
    for j in (1,2,4,8):
        flips |= tables!=tables[:,:,np.arange(16)^j]
    return flips.sum(axis=2),flips
def answer(tables,q):
    n,v=properties(tables)
    if q[0]=='diff':return (n[:,q[1]]-n[:,q[2]])>=q[3]
    if q[0]=='count':return n[:,q[1]]>=q[2]
    if q[0]=='bit':return v[:,q[1],q[2]]
    raise ValueError(q)
