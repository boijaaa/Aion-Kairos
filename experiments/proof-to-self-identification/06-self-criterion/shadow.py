"""Post-hoc test. An external part copies a pre-command script R, not U.
We intervene on U only, keeping the script and all other draws unchanged."""
from run import *
def check_shadow(out):
    panels=json.loads((out/'instruments.json').read_text())
    rules=json.loads((out/'frozen.json').read_text())
    bb,tabs=loss_tables(out)
    block=bb['test'];tab=tabs['test']
    rows=[];tr=[]
    for rep,p in enumerate(panels):
        dev=instruments(p)
        r=next(v for v in rules if v['rep']==rep and v['train']=='main')
        st=streams(rep,31,512)
        code=int(np.flatnonzero(dev[1][:,0]==1)[0])
        baseline=st['u'].copy()
        motor=np.random.default_rng(96000+rep).integers(2,size=baseline.shape,dtype=np.uint8)
        target=st['code']^code
        for exact in [True,False]:
            st['background'][:,1]=baseline^st['slip'] if exact else baseline
            for forced in [False,True]:
                st['u']=motor if forced else baseline
                x=diagnostic(st,dev,block,permutation(rep),'main')
                a,diff=choose(r['model'],x,st['tie'])
                y=task(st,dev,block,tab,a,r['decoder'],'main')
                good=a==target
                rows.append(dict(rep=rep,shadow='same' if exact else 'perfect',override=int(forced),n=len(y),
                    picked_self=int(good.sum()),ties=int((diff==0).sum()),self_strict=int(((diff!=0)&good).sum()),errors=int(y.sum())))
                if exact and not forced:assert not np.any(diff)
                if not exact and not forced:assert not np.any((diff!=0)&good)
                for i in range(len(y)):
                    tr.append(dict(rep=rep,case=i,shadow='same' if exact else 'perfect',override=int(forced),
                      script=pack(baseline[i]),u=pack(st['u'][i]),slip=pack(st['slip'][i]),
                      self_index=int(target[i]),tiecoin=int(st['tie'][i]),choice=int(a[i]),margin=int(diff[i])))
    table(out/'shadow_cases.csv',tr)
    table(out/'shadow.csv',combine(rows,['shadow','override'],['n','picked_self','ties','self_strict','errors']))
def pack(x):
    return int(np.packbits(x,bitorder='little')[0])
if __name__=='__main__':check_shadow(ROOT/'results')
