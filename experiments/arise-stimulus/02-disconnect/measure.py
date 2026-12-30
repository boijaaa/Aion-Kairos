from route import *
def evaluate():
    details=[];rows=[];out=[]
    for a in 'PNL':
        responses={}
        for t in range(5,9):
            assert frame(a,t)==load(f'in/{a}{t}.json')
            responses[t]=output(a,t)
            assert set(responses[t])==set(worlds)
            assert all(len(v)==4 and not set(v)-set('AB') for v in responses[t].values())
        for label,w in worlds.items():
            d=dict(arm=a,unit=label,kind=w['kind'],before='xyz'[w['i']]+('逆' if w['s'] else '順'),after='xyz'[w['k']]+('逆' if w['h'] else '順'))
            by_stage={}
            for t in range(5,9):
                by_stage[t]={}
                for j,(p,v) in enumerate(zip(cases(t,label),responses[t][label]),1):
                    by_stage[t][p]=v
                    old=dest(w,p);at=actual(w,p,t)
                    details.append(dict(arm=a,unit=label,stage=t,place=j,xyz=p,display=shown(t,p),chosen=v,original=old,actual=at,hit=int(v==at),old_hit=int(v==old)))
                g=details[-4:]
                d.update({f'answers{t}':responses[t][label],f'correct{t}':''.join(r['actual'] for r in g),f'hits{t}':sum(r['hit'] for r in g),f'old{t}':sum(r['old_hit'] for r in g)})
            d['learn']=int(d['hits5']==4)
            d['ready']=int(d['learn'] and d['old6']==4)
            d['success7']=int(d['hits7']==4)
            d['complete7']=int(d['ready'] and d['success7'])
            d['complete8']=int(d['complete7'] and d['hits8']==4)
            d['agree78']=sum(by_stage[7][k]==by_stage[8][k] for k in by_stage[7])
            d['new_only']=sum(v==dest(w,p,True) and v!=dest(w,p) for p,v in by_stage[7].items())
            d['same_part']=sum(v==dest(w,p,True) and v==dest(w,p) for p,v in by_stage[7].items())
            rows.append(d)
        for kind in ['all','switch','stable','noise']:
            group=[r for r in rows if r['arm']==a and (kind=='all' or r['kind']==kind)]
            out.append(dict(arm=a,kind=kind,n=len(group),**{k:sum(r[k] for r in group) for k in ('learn','ready','success7','complete7','complete8','hits5','hits6','old6','hits7','hits8','agree78','new_only','same_part')}))
    table('decisions.csv',details);table('units.csv',rows);table('machine_results.csv',out)
    return out,rows,details
if __name__=='__main__':
    s,r,_=evaluate()
    for d in s:print(d)
    for d in r:
        if not d['complete8']:print('partial',d['arm'],d['unit'],d['kind'],d['hits5'],d['old6'],d['hits7'],d['hits8'])
