"""Sensitivity to the size of old reference and to reusing the audit set."""
from simulate import *
def run():
    P=distributions()
    draw=sample(P,N,61231)
    rows=[]
    for g in (0,1):
        h=draw(g,256)
        for mode in ('stable','changed','inverted'):
            t=1-g if mode=='changed' else g
            z=draw(t,STEPS*WIDTH*2).reshape(N,STEPS,2,WIDTH).sum(3)
            q=draw(g,STEPS*WIDTH).reshape(N,STEPS,WIDTH).sum(2)
            c=z[:,:,0]>0
            if mode=='inverted':c=~c
            for size in (32,256):
                m=h[:,:size].sum(1)>0
                d=c.astype(int)-m[:,None].astype(int)
                for bank in ('fixed','fresh'):
                    past=q if bank=='fresh' else q[:,:1]
                    ma=-d*past>np.log(3)
                    ba=d*z[:,:,1]>np.log(3)
                    a=first(ma);b=first(ba)
                    for i in range(N):
                        rows.append([mode,size,bank,g,i,int(a[i]),int(b[i]),int(c[i,min(a[i],STEPS)-1]!=t) if a[i]<b[i] else -1])
    with (ROOT/'controls.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow('mode size bank old_goal id first_memory first_bird current_wrong_at_memory_first'.split())
        for mode in ('stable','changed','inverted'):
            for size in (32,256):
                for bank in ('fixed','fresh'):
                    group=[r for r in rows if r[:3]==[mode,size,bank]]
                    w.writerows(group)
                    print(mode,size,bank,sum(r[5]<r[6] for r in group),sum(r[6]<r[5] for r in group),sum(r[-1]==1 for r in group))
if __name__=='__main__':run()
