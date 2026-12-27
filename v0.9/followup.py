"""Exploratory decomposition: when does the self verdict change a choice?"""
if not __debug__:
    raise SystemExit("Checks require assertions. Disable -O and PYTHONOPTIMIZE.")

from summarize import save,out
import numpy as np,csv,gzip
def main():
    with gzip.open(out/'hist.csv.gz','rt') as f: raw=list(csv.reader(f))[1:]
    rows=[];bb=[]
    for probes in ('ordinary','random'):
        data=[r[1:] for r in raw if r[0]==probes]
        role=np.repeat([0,1],len(data))
        order,ea,eb,a,b,m,da,db,dab,au,bu,mu,dau,dbu,dabu,dp,w=np.array(2*data,dtype=np.int64).T
        me=np.where(role,b,a);peer=np.where(role,a,b)
        x=np.where(role,eb,ea)>0;y=np.where(role,ea,eb)>0
        # For an untested author, a rejected peer leaves the author's claim unchallenged.
        old=np.where(y,me,m)
        sym=np.where(x==y,m,np.where(x,peer,me))
        triggered=np.where(y,sym,old)
        correction=np.where(x&y,mu,triggered)
        blind_update=np.where(y,mu,old)
        same=(dab==0)&(dp==0)
        common=(ea+eb-dp)//2
        assert np.all((common>=0)&(common<=ea)&(common<=eb)&((ea+eb-dp)%2==0))
        for label,mask in [('all',w>0),('peer_failed',y),('both_failed',x&y),('only_self_failed',x&~y),
                           ('only_peer_failed',~x&y),('neither',~x&~y),('disagree_on_heldout',dab==1),('same_at_12',same),('different_at_12',~same),('same_peer_failed',same&y),('different_peer_failed',(~same)&y)]:
            weights=w*mask
            n=sum(int(z) for z in weights)
            def cnt(z):return int((weights*z).sum())
            def pct(z):return 100*cnt(z)/n
            for name,h in [('other_only',old),('self_if_other_failed',triggered),('self_always',sym),
                           ('self_if_other_failed_and_repair_both_fail',correction),
                           ('update_joint_if_other_failed',blind_update),('always_update_joint',mu)]:
                fix=cnt((old>0)&(h==0));harm=cnt((old==0)&(h>0))
                assert fix-harm==cnt(h==0)-cnt(old==0)
                rows.append(dict(probes=probes,subset=label,policy=name,n=n,perfect=cnt(h==0),pct=pct(h==0),
                              fixes=fix,harms=harm,diff_from_other_pp=100*(fix-harm)/n))
            bb.append(dict(probes=probes,subset=label,n=n,self_fails=pct(x),same12=pct(same),both_miss_same_probe=pct(common>0),own_passes_test_but_wrong=cnt((~x)&(me>0)),
                           self_wrong_on_heldout=pct(me>0),same_heldout=pct(dab==0),fair_tie_before=(pct(me==0)+pct(peer==0))/2))
    save('trigger.csv',rows);save('diagnosis.csv',bb)
if __name__=='__main__':main()
