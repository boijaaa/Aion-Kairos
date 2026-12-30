from pathlib import Path
import sys,numpy as np,json,shutil
sys.path[:0]=['lab','previous']
import bench,lab,experiment as prev
def cases(seed,b):
    ns=np.random.default_rng(7000000+seed).integers(0,3,b)
    E=prev.worlds(range(seed,seed+b),ns)
    return E,ns
def bank(r):
    W=np.array(json.load(open('previous/learning.json'))[7][4])
    return np.vstack([W,W+np.random.default_rng(350000+r).normal(size=(11,6))*.7])
if __name__=='__main__':
 W=np.vstack([np.zeros(6)]+[r[4] for r in json.load(open('previous/learning.json'))[:8]])
 E,n=cases(20000,300)
 p,w=bench.run(lab,E[:3],W)
 assert np.allclose(prev.simulate(E,W)[0],w,atol=1e-6)
 Y=np.stack([E[3]]+[np.array([((prev.generate(seed,k)[1]!=prev.generate(seed,k)[2])^(np.random.default_rng(i*1000000+seed).random(120)<.1)) for seed,k in zip(range(20000,20300),n)]) for i in (2,3)])
 stable=Y.all(0)
 print('repeat positive',stable.sum())
 for j in range(9):
    print(j,((p[:,j]-Y)**2).mean(),(stable&(p[:,j]<.5)).sum(),(stable&(p[:,:j+1]<.5).all(1)).sum(),flush=True)
 np.savez_compressed('panel.npz',p=p,w=w,Y=Y,W=W)
 E,_=cases(21000,96)
 np.savez_compressed('work.npz',H=E[0],degree=E[1],obs=E[2],y=E[3],W=bank(999))
 for name in ['ocean','tree','sky']:
    q=Path('roles')/name
    q.mkdir(exist_ok=True)
    for f in ('lab/bench.py','lab/lab.py','work.npz'):shutil.copy(f,q)
    idx=np.array([np.random.default_rng(550+j).permutation(len(p)) if name=='tree' else np.arange(len(p)) for j in range(9)])
    np.savez_compressed(q/'past.npz',pred=p[idx,np.arange(9)[:,None]],post=w[idx,np.arange(9)[:,None]],rep=Y[:,idx].transpose(1,2,0,3),W=W)
