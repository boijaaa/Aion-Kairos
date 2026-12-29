"""Post-hoc frozen readout diagnostics for the freely allocated experiment."""
from run import *
from components.search import vote
from analyze import read

def main(folder):
    p=json.loads((folder/'policies.json').read_text())
    tests={(z['condition'],z['seed']):z for z in read(folder,'tests.csv') if z['intervention']=='full'}
    records=[]
    for i in range(32):
        z=tests['adaptive',i]
        f=Frame(i,rng(i,6),2048,proof['target'],'adaptive',z['copy'],True)
        m=p[f'{i}_adaptive'][-1]['program']
        assert all(z[k]==v for k,v in measure(f,m).items())
        cols=[f.order.tolist().index(c) for c in m['rule']['cols']]
        assert sorted(cols)==[3,4,5,6]
        par=m['rule']['table']
        assert all(x==((j.bit_count()%2)^par[0]) for j,x in enumerate(par))
        assert f.write[m['buttons'][0]]==f.read[m['buttons'][1]]>=0
        tags=np.array([projections(i).index(k) for k in m['g']])
        for change in ('intact','move_memory'):
            x=f.prepare(m,change)
            for width in (1,2,4,8,12,20):
                v,gap=vote(m['rule'],x[:,:,:width],f.tie)
                f.cost(v,m['g'])
                same=(tags[v]==f.h)
                records.append(dict(seed=i,intervention=change,width=width,n=f.n,
                             hits=int(same.sum()),ties=int((gap==0).sum()),
                             wrong2=int(f.second.sum())))
    save(folder/'probes.csv',records)
    for change in ('intact','move_memory'):
        for width in (1,2,4,8,12,20):
            sel=[r for r in records if r['intervention']==change and r['width']==width]
            print(change,width,*[sum(r[k] for r in sel) for k in ('hits','ties','wrong2','n')])
if __name__=='__main__':main(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'choice')
