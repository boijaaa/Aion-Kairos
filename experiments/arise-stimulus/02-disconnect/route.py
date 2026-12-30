from study import *
# Three raw attributes in {0,1}. Fixed choices across 6 switch cases
# for all choices of distinct ordered attribute pairs.
def build():
    labels='DBRHGFMVTSKJ'
    specs=[(x%3,x//3,(x+1+(x//3))%3,(x//3)^int(x%3==1)) for x in range(6)]
    worlds=[dict(kind='switch',i=i,s=s,k=k,h=h) for i,s,k,h in specs]
    for mode in ('stable','noise'):
        for j in range(3):
            b=(j%2)^int(mode=='noise')
            worlds.append(dict(kind=mode,i=j,s=b,k=j,h=b))
    return dict(zip(labels,ordered(worlds,247)))
worlds=build()
def cases(t,label):
    parity={0:0,5:1,6:0,7:1,8:1}[t]
    return ordered([''.join(map(str,v)) for v in itertools.product((0,1),repeat=3) if sum(v)%2==parity],138*t+ord(label))
def dest(w,p,new=False):
    return 'AB'[int(p[w['k' if new else 'i']])^w['h' if new else 's']]
def actual(w,p,t):
    d=dest(w,p,t>=6)
    if t==6 and w['kind']=='noise' and p==('000','101','011')[w['i']]:
        return 'BA'[int(d=='B')]
    return d
def shown(t,p):
    if t==8: return p[2]+p[0]+p[1]
    return p
def frame(a,t):
    if t in (6,7):prev=output(a,t-1)
    logs={}
    for label in ordered(worlds,55*t):
        w=worlds[label]
        if t==5:
            data=' '.join(p+dest(w,p) for p in cases(0,label))
        if t in (6,7):
            data=' '.join(p+d+('○' if d==actual(w,p,t-1) else '×') for p,d in zip(cases(t-1,label),prev[label],strict=True))
        if t==8:data='未着'
        now=' '.join(shown(t,p) for p in cases(t,label))
        logs[label]=[data,now]
    return logs
def make(t):
    for a in arms:dump(f'in/{a}{t}.json',frame(a,t))
if __name__=='__main__':
    import sys
    for t in sys.argv[1:]:make(int(t))
