if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

from run import *
from follow import test
from analyze import load
from scipy.stats import norm


def check_effects(e):
    """Rebuild thresholds from discovery data alone and verify the held-out tables."""
    arms = ('merged', 'late', 'zero_first', 'late_completed', 'no_a', 'no_b')
    assert set(e.seed) == set(range(512)) | set(range(1024, 1536))
    assert set(e.edge) == set(range(D)) and not e.duplicated(['seed', 'edge']).any()
    assert e.path.isin([0, 1]).all() and np.isfinite(e.to_numpy()).all()
    table = pd.read_csv(OUT / 'effects_summary.csv').set_index(
        ['phase', 'arm', 'threshold_type'], verify_integrity=True)
    assert len(table) == 4 * len(arms)
    discovery, zeros, paths = e.seed < 512, e.truth.abs() < 1e-12, e.path == 1
    assert (discovery & zeros).sum() == 5622 and (~discovery & zeros).sum() == 5795
    assert (~discovery & paths).sum() == 145 and e.loc[~discovery & paths, 'seed'].nunique() == 115
    # Correct directions on 145 held-out paths and false positives on 5,795 null entries.
    expected = {'merged': (104, 276), 'late_completed': (102, 264), 'late': (4, 284),
                'zero_first': (42, 288), 'no_a': (2, 252), 'no_b': (2, 251)}
    hits = {}
    for arm in arms:
        strength = e[arm].abs()
        cut = np.quantile(strength[discovery & zeros], .95, method='higher')
        right = np.sign(e[arm]) == np.sign(e.truth)
        for phase, subset in [('main', discovery), ('test', ~discovery)]:
            for name, threshold in [('fixed', .05), ('calibrated', cut)]:
                row = table.loc[phase, arm, name]
                selected = strength >= threshold
                hit = subset & paths & selected & right
                flagged = (subset & zeros & selected).sum()
                n, null_n = (subset & paths).sum(), (subset & zeros).sum()
                assert (row.cross_n, row.cross_hits, row.zeros_n, row.zeros_flagged) == (
                    n, hit.sum(), null_n, flagged), (phase, arm, name)
                np.testing.assert_allclose([row.threshold, row.fpr, row.hit_rate],
                                           [threshold, flagged / null_n, hit.sum() / n],
                                           rtol=0, atol=1e-14)
                if phase == 'test' and name == 'calibrated':
                    assert (hit.sum(), flagged) == expected[arm], arm
                    hits[arm] = hit
    assert (hits['merged'] & hits['late_completed']).sum() == 101
    assert (hits['merged'] & ~hits['no_a'] & ~hits['no_b'] & ~hits['late']).sum() == 99


def check_adoption(f):
    """The two gates use the same 512 cases per setting."""
    summary = pd.read_csv(OUT / 'follow_summary.csv').set_index(['kind', 'mode'], verify_integrity=True)
    for kind, expected in [('unrelated', (1, 413)), ('paired', (429, 495))]:
        data = f[(f.kind == kind) & (f['mode'] == 'switch')]
        assert len(data) == 512 and set(data.seed) == set(range(512, 1024))
        accepted = data.log_bf > np.log(19)
        confident = data.confidence >= .9
        assert (data.accept == accepted).all() and (data.confident == confident).all()
        assert (accepted.sum(), confident.sum()) == expected
        row = summary.loc[kind, 'switch']
        assert row.n == 512 and (row.accepted, row.confident) == expected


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
    check_effects(e)
    check_adoption(f)
    case=json.loads((OUT/'case62.json').read_text())
    mat10=np.loadtxt(OUT/'aligned_observations.csv',delimiter=',').reshape(10,6,6)
    final=np.loadtxt(OUT/'final_logos.csv',delimiter=',')
    np.testing.assert_allclose(mat10.mean(0),final,rtol=0,atol=1e-14)
    assert case['cross_paths']==[[5,1]]
    assert np.isclose((final@final)[5,1],-.20031169701781143)
    print('All checks passed')
if __name__=='__main__':main()
