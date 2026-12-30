"""Recompute selected policies with a different least-squares solver. Remove paths and swap dynamics."""
from audit import *
def verify():
    out=[]
    hist=records('history.csv')
    scores=records('audit.csv')
    for r,s in zip(records('selected.csv'),scores):
        i=int(r['id']); mode=r['mode'];bank=r['slots']
        p=literal_eval(r['program'])
        ds=generate(i)
        task='different' if mode=='blind' else mode
        def score(program,target=task,part=2):
            x=ds[0].read(program,bank)
            y=ds[0].future[task]
            X=np.column_stack((np.ones(len(x)),x))
            reg=np.diag([0]+[np.sqrt(.1)]*x.shape[1])
            b=np.linalg.lstsq(np.vstack((X,reg)),np.vstack((y,np.zeros((len(reg),4)))),rcond=None)[0]
            pred=(ds[part].read(program,bank)@b[1:]+b[0]).clip(0,1)
            return ((pred-ds[part].future[target])**2).mean()
        if mode!='blind':
            best=min(float(a['mse']) for a in hist if a['mode']==mode and int(a['id'])==i)
            assert np.isclose(best,score(p,part=1))
        full=score(p)
        assert np.isclose(full,float(r['test'])) and np.isclose(score(()),float(r['baseline']))
        removed=[score(p[:j]+p[j+1:]) for j in range(len(p))]
        swap='rotated' if task!='rotated' else 'different'
        out.append([i,mode,s['behavior'],s['groups'],full,min(removed or [full]),score(p,swap),score((),swap)])
    save('removal.csv','id mode paths groups mse best_removal swapped swapped_base',out)
    for m in RATES:
        rows=[a for a in out if a[1]==m]
        print(m,np.mean([a[4:] for a in rows],0),sum(a[5]>a[4] for a in rows),sum(a[6]>a[7] for a in rows))
    print('verified',len(out))
if __name__=='__main__':verify()
