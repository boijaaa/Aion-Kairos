"""Evaluation side. Latent types and results never passed into fit."""
from hypotheses import *
from learner import Search,freq_fit,decode
import csv,random
from math import log2
def save(file,header,rows):
    with (ROOT/file).open('w',newline='') as f:
        wr=csv.writer(f);wr.writerow(header.split());wr.writerows(rows)

def read_public():
    with (ROOT/'dossiers.csv').open() as f:
        d=list(csv.DictReader(f))
    return np.array([INDEX[tuple(int(r[key]) for key in ('positive','negative','pool1','pool2','pool3'))] for r in d]).reshape(68,16)

def run():
    names,A=generate()
    search=Search(names,A)
    real=read_public()
    rng=random.Random(402)
    def sim(name,sign,tie):
        return A[names.index((name,sign,tie))]
    def sample():return np.array([[rng.choice(row) for _ in X] for row in LEGAL])
    def scramble():
        out=real.copy()
        for row in out:rng.shuffle(row)
        return out
    datasets={'main':real,'opposite':sim('min5','up','first'),
        'reverse':sim('min5','down','last'),'leftmost':sim('order','up','first'),
        'random':sample(),'shuffled':scramble()}
    save('hypotheses.csv','id feature direction tie same_as_source',
         [[i,*k,int(np.array_equal(A[i],real))] for i,k in enumerate(names)])
    folds=[];cases=[];summary=[];cards=[];ranks=[]
    for label,public in datasets.items():
        trial=[]
        for fam in sorted(set(F)):
            train=[(x,int(public[w,x])) for w in range(68) if F[w]!=fam for x in X]
            rng.shuffle(train)
            best,basic,scores=search.fit(train)
            ix=best[0]
            folds.append([label,fam,len(train),len(real.ravel())-len(train),ix,*names[ix],
                          ' '.join(map(str,best)),basic[0],round(scores[ix],4)])
            if label=='main':
                ranks.extend([[fam,i,round(s,5)] for i,s in enumerate(scores)])
            counts,z=freq_fit(train)
            for w in range(68):
                if F[w]!=fam:continue
                for x in X:
                    k=int(public[w,x])
                    if label=='main':cards.append([fam,x,*KEYS[k]])
                    for mode,j in [('freq',None),('shape',basic[0]),('search',ix)]:
                        freq=mode=='freq'
                        if freq:
                            # Conditional hit probability uses true world ONLY for grading.
                            r=counts[x]
                            pr=(1+r[k])/z[x,w]
                            options=[u for u in r if u in SET[w]]
                            top=min(options,key=lambda u:(-r[u],u)) if options else LEGAL[w][0]
                            mass=np.array([C[v]/z[x,v] if k in SET[v] else 0. for v in range(68)])
                            y=UP[x][int(np.argmax(mass@SAFE[:,UP[x]]))]
                            _,pattern,fb=decode(x,k,None)
                        else:
                            top=A[j,w,x]
                            pr=.99*float(top==k)+.01/len(LEGAL[w])
                            y,pattern,fb=decode(x,k,A[j])
                        err=sum(a in '01' and int(a)!=T[w][i] for i,a in enumerate(pattern))
                        trial.append([label,mode,fam,w,C[w],x,k,int(top==k),-log2(pr),y,int(SAFE[w,y]),
                            pattern,pattern.count('1')+pattern.count('0'),err,fb])
                    y,pat,fb=decode(x,k,None)
                    trial.append([label,'facts',fam,w,C[w],x,k,0,0,y,int(SAFE[w,y]),
                        pat,pat.count('1')+pat.count('0'),0,fb])
        cases.extend(trial)
        for mode in ('facts','freq','shape','search'):
            rows=[r for r in trial if r[1]==mode]
            def weighted(i):return sum(r[4]*r[i] for r in rows)
            n=weighted(10)
            summary.append([label,mode,weighted(7) if mode!='facts' else '',n,7680-n,
                weighted(12),weighted(13),weighted(14),sum(r[7] for r in rows) if mode!='facts' else '',sum(r[10] for r in rows)])
            if mode=='search' or label=='main': print(summary[-1])
    save('folds.csv','scenario family train test id feature direction tie tied_models shape_id log_likelihood',folds)
    save('train_scores.csv','family id log_likelihood',ranks)
    save('results.csv','scenario model conditional_hits bird professor certain errors fallback hits_68 bird_68',summary)
    save('trials.csv','scenario model family table copies start key conditional_hit conditional_bits target bird pattern certain errors fallback',cases)
    save('public.csv','fold start p q c1 c2 c3',cards)
if __name__=='__main__':run()
