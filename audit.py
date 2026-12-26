"""Post-hoc false positive calibration and case export. Frozen discovery cutoffs, new cases."""
from run import *
ARMS=['merged','late','zero_first','late_completed','no_a','no_b']
def sample(seed):
    truth,h,obs=make_case(seed)
    s=run(*obs)
    vals=outputs(obs,h,s)
    yy=off(square(truth))
    m=off(cross_mask(truth,h,s['ma'],s['mb']))
    rows=np.column_stack([np.full(D,seed),np.arange(D),yy,m]+[off(vals[k]) for k in ARMS])
    return rows
def archive():
    with ProcessPoolExecutor(4) as pool:
        raw=np.concatenate(list(pool.map(sample,list(range(512))+list(range(1024,1536)),chunksize=12)))
    d=pd.DataFrame(raw,columns=['seed','edge','truth','path']+ARMS)
    for col in ['seed','edge','path']:d[col]=d[col].astype(int)
    d.to_csv(OUT/'effects.csv.gz',index=False,compression=dict(method='gzip',mtime=0))
    rows=[]
    zeros=(abs(d.truth)<1e-12)
    init=d.seed<512
    for arm in ARMS:
        cut=float(np.quantile(abs(d.loc[init&zeros,arm]),.95,method='higher'))
        for phase,m in [('main',init),('test',~init)]:
            for c,threshold in [('fixed',.05),('calibrated',cut)]:
                test=m & d.path.astype(bool)
                good=(abs(d[arm])>=threshold)&(np.sign(d[arm])==np.sign(d.truth))
                fp=m & zeros
                rows.append([phase,arm,c,threshold,test.sum(),(good&test).sum(),fp.sum(),(fp&(abs(d[arm])>=threshold)).sum()])
    out=pd.DataFrame(rows,columns='phase arm threshold_type threshold cross_n cross_hits zeros_n zeros_flagged'.split())
    out['fpr']=out.zeros_flagged/out.zeros_n
    out['hit_rate']=out.cross_hits/out.cross_n
    out.to_csv(OUT/'effects_summary.csv',index=False)
    print(out.round(4).to_string(index=False))
    c=d[init & (d.path==1)]
    def ok(k):
        return (abs(c[k])>=.05)&(np.sign(c[k])==np.sign(c.truth))
    print('joint without either partner or late:',sum(ok('merged') & ~ok('no_a') & ~ok('no_b') & ~ok('late')))
    eg=score(62,detail=True)[-1]
    (OUT/'case62.json').write_text(json.dumps(eg,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    np.savetxt(OUT/'aligned_observations.csv',np.vstack(eg['aligned_observations']),fmt='%.17g',delimiter=',')
    np.savetxt(OUT/'final_logos.csv',eg['final_logos'],fmt='%.17g',delimiter=',')
if __name__=='__main__':archive()
