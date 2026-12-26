from run import *
from scipy.stats import t
def ci(x,level=.95):
    v=x.dropna().to_numpy()*100
    d=t.ppf((1+level)/2,len(v)-1)*v.std(ddof=1)/np.sqrt(len(v))
    return len(v),v.mean(),v.mean()-d,v.mean()+d,(v>0).sum(),(v<0).sum()
def write(rows,cols,f):
    out=pd.DataFrame(rows,columns=cols.split())
    out.to_csv(OUT/(f+'.csv'),index=False)
    return out
def load(n):return pd.read_csv(OUT/(n+'.csv.gz'))
def analyze():
    d,l,p,f=[load(n) for n in ['decision','matches','path','follow']]
    g=d[d.kind=='paired']
    stats=g.pivot(index='seed',columns='arm',values='accuracy')
    stats['best']=stats[['alone_a','alone_b']].max(1)
    stats['remaining_best']=stats[['no_a','no_b']].max(1)
    stats.mean().to_frame('accuracy').to_csv(OUT/'rates.csv')
    means=d.groupby(['kind','arm']).agg(n=('accuracy','count'),accuracy=('accuracy','mean'),rmse=('rmse','mean'),regret=('regret','mean'))
    means.to_csv(OUT/'decision_summary.csv')
    dif=[]
    for other in ['no_alignment','late','random','best','start','frozen','given_map','zero_first','remaining_best','a_only','b_only','late10','late_completed','single_pool']:
        lev=.9875 if other in ('no_alignment','late','random','best') else .95
        dif.append(['main','merged',other,lev,*ci(stats.merged-stats[other],lev)])
    dif.append(['main','zero_first','late',.95,*ci(stats.zero_first-stats.late)])
    lk=l.groupby(['kind','mode']).agg(n=('seed','size'),exact=('exact','sum'),node=('node','mean'),switches=('switches','mean'),queries=('queries','mean'),rmse=('structure_rmse','mean'),conf=('confidence','mean'))
    lk.to_csv(OUT/'alignment_summary.csv')
    paths=p.groupby('arm')[['n','hits','zeros','false_positive']].sum()
    paths['rate']=paths.hits/paths.n
    paths['fp_rate']=paths.false_positive/paths.zeros
    paths.to_csv(OUT/'path_summary.csv')
    fs=f.groupby(['kind','mode']).agg(n=('seed','size'),valid=('accuracy','count'),accuracy=('accuracy','mean'),own=('own','mean'),gate_accuracy=('gate_accuracy','mean'),conf_accuracy=('conf_accuracy','mean'),rmse=('rmse','mean'),regret=('regret','mean'),exact=('exact','sum'),equivalent=('equivalent','sum'),unknown=('unknown','mean'),accepted=('accept','sum'),confident=('confident','sum'))
    fs.to_csv(OUT/'follow_summary.csv')
    follow=f[f.kind=='paired'].pivot(index='seed',columns='mode',values='accuracy')
    for other in ('random','active','cover','start'):
        dif.append(['follow','switch',other,.95,*ci(follow['switch']-follow[other])])
    for kind in ('paired','unrelated','twins'):
        z=f[(f.kind==kind)&(f['mode']=='switch')]
        dif.append([kind,'gate_accuracy','accuracy',.95,*ci(z.gate_accuracy-z.accuracy)])
    c=write(dif,'test a b level valid delta low high wins losses','differences')
    print('MAIN',stats.mean().round(5).to_string())
    print(c.round(4).to_string(index=False))
    print(fs.round(4).to_string())
    print('both sides improved',((stats.merged>stats.remaining_best)).sum(),'with unique path',sum(p.query('arm=="merged"').n>0))
    print(paths.round(4).to_string())
    print('non scored',d[d.accuracy.isna()].groupby('kind').seed.unique())
    print('follow non scored',f[f.accuracy.isna()].groupby('kind').seed.unique())
    print('phase',f.query('kind=="paired" and mode=="switch"').phase.value_counts())
if __name__=='__main__':analyze()
