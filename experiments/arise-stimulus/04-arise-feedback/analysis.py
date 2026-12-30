"""Aggregate and validate saved summaries; no results are returned to a policy."""
from recheck import count
from study import *
from collections import defaultdict
def total(rows,k):return sum(int(r[k]) for r in rows)
def group(rows,*keys):
    groups=defaultdict(list)
    for r in rows:groups[tuple(r[k] for k in keys)].append(r)
    return groups
def sumrow(g,keys):
    return {k:total(g,k) for k in keys.split()}
def matched(z):
    d=sumrow(z,'n ask changes n8 right fix broken net better worse')
    d['solo']=d['right']-d['net']
    d['acc_pct']=round(100*d['right']/d['n8'],6)
    d['gain_pp']=round(100*d['net']/d['n8'],6)
    assert d['net']==d['fix']-d['broken']
    return d
def audit(rows):
    for r in rows:
        assert int(r['n'])*8==int(r['n8']) and int(r['net'])==int(r['fix'])-int(r['broken'])
        assert int(r['ask'])<=int(r['n']) and int(r['right'])<=int(r['n8'])
    for name in ('freeze',):
        for r in read(name):
            doc=(LOG/'policies'/f"{r['seed']}_{r['split']}.json").read_text()
            assert hashlib.sha256(doc.encode()).hexdigest()==r['snapshot']
    model=json.loads((LOG/'policies'/'8200_56.json').read_text())[0]
    hits=err=0
    for r in read('test_example'):
        x=list(map(int,r['candidates'].split()))
        y=W[int(r['rule'])-1,int(r['perm'])]
        obs=int(r['mask'])
        s=int(r['ties'])-1;q=model['choice'][s]
        assert q==int(r['anonymous'])
        real=model['key'][q]
        assert label(real)==r['question']
        bit=0 if q==NONE else int(peer.answer(H[x][None,:,:],QUEST[real])[0])
        if q!=NONE:assert int(r['reply'])==bit
        for key,p,errkey in [('alone',model['ranks'][s][NONE][0],'alone_error_mask'),('selected',model['ranks'][s][q][bit],'new_error_mask')]:
            assert int(r[key])==1+p
            bad=(int(y)^int(HM[x[p]]))&~obs
            assert bad==int(r[errkey])
            if key=='selected':err+=bad.bit_count()
        hits+=8
    assert hits-err==int(next(r for r in rows if r.get('mode')=='learned' and r['context']=='main' and r['seed']=='8200')['right'])
    for (ctx,held,seed),z in group(read('runs'),'context','held','seed').items():
        by={r['mode']:r for r in z}
        assert len(by)==11 and all(int(r['right'])-int(r['net'])==int(by['solo']['right']) for r in z)
        assert all(by[k]['ask']==by['learned']['ask'] for k in ('kind','time','both','mix_answer','uniform','common'))
def main():
    a=read('runs');b=read('by_rule');c=read('recheck')
    rolling=read('rolling');rep=read('replication')
    assert len(a)==825 and len(b)==4070 and len(c)==840 and len(rolling)==len(rep)==1440
    audit(a+b+c+rolling+rep)
    agg=[]
    for (ctx,mode),z in group(a,'context','mode').items():
        agg.append(dict(context=ctx,mode=mode,**matched(z),wins=sum(int(r['net'])>0 for r in z),ties=sum(int(r['net'])==0 for r in z)))
    write('summary',agg)
    allrules=[]
    for k in IDS:
        z=[r for r in b if r['rule']==k and r['mode']=='learned' and r['context']!='split']
        d=matched(z)
        row=dict(rule=k,flips=count(k),context=z[0]['context'],**d)
        for name,records in [('recheck',c),('rolling',rolling),('replication',rep)]:
            t=[r for r in records if r['rule']==k and (r.get('condition')=='repeat' or r.get('block')=='12')]
            row[name+'_net']=total(t,'net') if t else ''
            row[name+'_pp']=matched(t)['gain_pp'] if t else ''
        allrules.append(row)
    write('rules',allrules)
    curves=[]
    for label1,data in [('rolling',rolling),('replication',rep)]:
        for sub,ids in [('all',IDS[4:]),('main',IDS[4:6]),('novel',IDS[6:])]:
            for (k,),z in group([r for r in data if r['rule'] in ids],'block').items():
                assert len(z)==10*len(ids)
                r=dict(run=label1,set=sub,block=k,**matched(z),**sumrow(z,'feedback explore_right mixed_hits always_hits time_hits'))
                r['avg_trials']=round(r['feedback']/len(z),2)
                r['rule_wins']=sum(total(g,'net')>0 for g in group(z,'rule').values())
                r['trial_wins']=sum(int(t['net'])>0 for t in z)
                for x in ['time','mixed','always']:
                    r[x+'_pp']=round(100*(r['right']-r[x+'_hits'])/r['n8'],6)
                curves.append(r)
    write('progress',curves)
    print('Test trace agrees with saved policy. Checked',len(a+b+c+rolling+rep),'records.')
if __name__=='__main__':main()
