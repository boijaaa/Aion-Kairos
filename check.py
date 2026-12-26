from run import *
from follow import test
from analyze import load
from scipy.stats import norm
from scipy.special import logsumexp
import csv
def main():
    d,l,p,f,e=[load(k) for k in ('decision','matches','path','follow','effects')]
    assert (len(d),len(l),len(p),len(f),len(e))==(16384,4096,4608,6400,30720)
    assert not d.duplicated(['seed','kind','arm']).any()
    assert not l.duplicated(['seed','kind','mode']).any()
    assert not f.duplicated(['seed','kind','mode']).any()
    assert np.array_equal(np.take_along_axis(MAP,INV,axis=1),np.tile(np.arange(D),(H,1)))
    dd=d.pivot(index=['kind','seed'],columns='arm',values='accuracy')
    np.testing.assert_allclose(dd.merged,dd.single_pool,equal_nan=True)
    for seed,kind in [(0,'paired'),(62,'paired'),(147,'paired'),(383,'paired'),(511,'paired'),(23,'twins'),(15,'unrelated')]:
        w,h,obs=make_case(seed,kind)
        a,b,ma,mb,coins=obs
        r=run(*obs)
        assert np.allclose(r['final'],np.mean(r['merged'],axis=0))
        # Change every cell that was never disclosed. Neither trajectory nor decisions should change.
        x,y=a.copy(),b.copy()
        x[:,~r['ma']]+=8.3
        y[:,~r['mb']]-=9.1
        r2=run(x,y,ma,mb,coins)
        assert r2['trace']==r['trace'] and np.allclose(r2['final'],r['final'])
        # Direct joint Gaussian mixture check, independent of vectorized Bayes factors.
        ma1,mb1=r['ma'],r['mb']
        qa=norm.pdf(a.mean(0)[:,None],V[None,:],SD/np.sqrt(R))
        qb=norm.pdf(b.mean(0)[:,None],V[None,:],SD/np.sqrt(R))
        for g in (h,r['h'],2,713):
            qb1=qb[MAP[g]]
            if SIGN[g]<0:qb1=qb1[:,::-1]
            overlap=ma1&mb1[MAP[g]]
            direct=np.log(((qa*qb1)@PR)/((qa@PR)*(qb1@PR)))[overlap].sum()
            np.testing.assert_allclose(direct,np.log(r['p'][g])+r['log_bf']+np.log(H),rtol=1e-9,atol=1e-8)
        # Role swap, preserving each instrument and renaming all query tie breakers.
        rr=run(b,a,mb,ma,coins[:,::-1])
        assert MAP[rr['h']].tolist()==INV[r['h']].tolist() and SIGN[rr['h']]==SIGN[r['h']]
        assert np.allclose(rr['final'][MAP[r['h']]]*SIGN[r['h']],r['final'])
        rows,logs,paths,_,_=score(seed,kind)
        for data,table in ((rows,d),(logs,l)):
            saved=table[(table.seed==seed)&(table.kind==kind)].reset_index(drop=True)
            pd.testing.assert_frame_equal(pd.DataFrame(data,columns=table.columns),saved,check_dtype=False)
    for seed,kind in [(512,'paired'),(587,'twins'),(1023,'unrelated')]:
        vals=pd.DataFrame(test((seed,kind)),columns=f.columns)
        vals["unknown"]=pd.to_numeric(vals["unknown"],errors="coerce")
        pd.testing.assert_frame_equal(vals,f[(f.seed==seed)&(f.kind==kind)].reset_index(drop=True),check_dtype=False)
    assert (set(e[e.seed>=1024].seed)&set(f.seed))==set()
    for arm in ('merged','late','zero_first','no_a','no_b','late_completed'):
        before=e[e.seed<512]
        assert ((before.path==1)&(abs(before[arm])>=.05)&(np.sign(before[arm])==np.sign(before.truth))).sum()==p[p.arm==arm].hits.sum()
    thresholds=pd.read_csv(OUT/'effects_summary.csv')
    kept=thresholds.query('phase=="test" and threshold_type=="calibrated"').set_index('arm').threshold
    unseen=e[(e.path==1)&(e.seed>=1024)]
    def hit(k):
        return (abs(unseen[k])>=kept[k]) & (np.sign(unseen[k])==np.sign(unseen.truth))
    assert len(unseen)==145 and unseen.seed.nunique()==115
    assert hit('merged').sum()==104 and hit('late').sum()==4
    assert sum(hit('merged')&~hit('no_a')&~hit('no_b')&~hit('late'))==99
    case=json.loads((OUT/'case62.json').read_text())
    mat10=np.loadtxt(OUT/'aligned_observations.csv',delimiter=',').reshape(10,6,6)
    final=np.loadtxt(OUT/'final_logos.csv',delimiter=',')
    np.testing.assert_allclose(mat10.mean(0),final,rtol=0,atol=1e-14)
    assert case['cross_paths']==[[5,1]]
    assert np.isclose((final@final)[5,1],-.20031169701781143)
    print('All checks passed')
if __name__=='__main__':main()
