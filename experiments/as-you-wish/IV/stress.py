"""Teacher can change the tie choice while still optimal against the old bird."""
from limits import *
def test():
    # Compile all observationally identical cases into bit sets, exactly the
    # selection condition of recover.decode(..., 'optimal') without extra tests.
    masks=defaultdict(lambda:[0]*16)
    for w in range(68):
        _,_,v,plans=offers(w)
        for key,winbits in plans.items():
            mm=masks[key]
            for x,a in enumerate(v):
                if ((winbits>>x)&1)==a:
                    mm[x]|=1<<w
    wins=[ALL]*16
    for key,ms in masks.items():
        for x,h in enumerate(ms):
            if not h:continue
            wins[x] &= (~h | SAFE[choose(h,x)])
    for w in range(68):
        for x,k in enumerate(offers(w)[0]):
            assert masks[k][x]==decode(x,k,(),'optimal')
    old={(int(a['type']),int(a['start'])):int(a['professor']) for a in read('previous.csv')}
    b=g=l=0
    with (D/'stress.csv').open('w',newline='') as f:
        wr=writer(f);wr.writerow(['table','start','copies','baseline','guarantee'])
        for w in range(68):
            for x in X:
                a=old[w,x];y=(wins[x]>>w)&1
                wr.writerow([w,x,C[w],a,y])
                b+=C[w]*y;g+=C[w]*(y>a);l+=C[w]*(y<a)
    print('adaptive tie: bird, gained, lost',b,g,l)
if __name__=='__main__':test()
