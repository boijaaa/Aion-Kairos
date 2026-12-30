"""Extra tests. Discard perfect models and separate visible forecasts from conditional replay."""
from experiment import *

def evaluate():
    names,A=generate()
    public=read_public()
    drop={i for i,a in enumerate(A) if np.array_equal(a,public)}
    assert len(drop)==4
    S=Search(names,A)
    logs=[]; lines=[]
    for fam in sorted(set(F)):
        training=[(x,int(public[w,x])) for w in range(68) if F[w]!=fam for x in X]
        best,sh,ll=S.fit(training)
        restricted=max((j for j in range(len(A)) if j not in drop),key=lambda j:ll[j])
        nx=[Counter(k for a,k in training if a==x) for x in X]
        for tag,j in [('all',best[0]),('removed',restricted),('shape',sh[0]),('freq',None)]:
            stats=Counter()
            for w in range(68):
                if F[w]!=fam:continue
                for x in X:
                    k=int(public[w,x])
                    h=nx[x] if j is None else S.counts[j][x]
                    mode=min(h,key=lambda u:(-h[u],u))
                    mass=(.99*h[k]/sum(h.values())+.01/len(KEYS))
                    stats['hits']+=int(mode==k)
                    stats['bits']-=log2(mass)
                    stats['n']+=1
                    if j is not None:
                        y,pat,fb=decode(x,k,A[j])
                        stats['conditional']+=C[w]*int(A[j,w,x]==k)
                        stats['bird']+=C[w]*int(SAFE[w,y])
                        stats['fallback']+=C[w]*fb
                        stats['errors']+=C[w]*sum(a in '01' and int(a)!=T[w][i] for i,a in enumerate(pat))
            lines.append([tag,fam,j,*[stats[k] for k in ('n','hits','bits')],*[stats[k] if j is not None else '' for k in ('conditional','bird','fallback','errors')]])
    save('ablation.csv','mode family id n_68 public_hits_68 sum_bits_68 conditional_hits bird fallback errors',lines)
    for tag in ('all','removed','shape','freq'):
        rows=[r for r in lines if r[0]==tag]
        print(tag,Counter(r[2] for r in rows),[round(sum(r[i] or 0 for r in rows),3) for i in range(3,10)])
if __name__=='__main__':evaluate()
