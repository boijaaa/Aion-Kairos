"""Replay the fixed inputs, verify the receipts and regenerate tables (offline)."""
from study import *
from route import worlds,frame
from ratings import text_score
from measure import evaluate
from visit import base,later,evaluate_visit,features,name,visit,mapping
from extra import extra_results,options,follow
from collections import Counter

def verify():
    assert len(list((root/'out').glob('*.json')))==42
    snapshots={p.name:p.read_text(encoding='utf8') for p in (root/'in').glob('*.json')}
    write_texts()
    for a in arms:
        for t in range(14):
            data=json.loads(snapshots[f'{a}{t}.json'])
            if t in range(5,9):expected=frame(a,t)
            elif t==10:expected=base()
            elif t==11:expected=later()
            elif t==12:expected=options()
            elif t==13:expected=follow(a)
            else:expected=load(f'in/{a}{t}.json')
            assert data==expected and set(data)==set(output(a,t))
            dump(f'in/{a}{t}.json',expected)
    for t in (0,4,5,8,9,10,11,12):
        assert all(load(f'in/{a}{t}.json')==load(f'in/P{t}.json') for a in arms)
    raw,txt=text_score();s,units,d=evaluate()
    assert len(raw)==162 and len(d)==576
    assert Counter(w['kind'] for w in worlds.values())==dict(switch=6,stable=3,noise=3)
    assert len({(w['i'],w['k']) for w in worlds.values() if w['kind']=='switch'})==6
    assert all(r['hits5']==48 and r['hits6']==33 and r['hits7']==48 and r['hits8']==48 for r in s if r['kind']=='all')
    assert all(r['complete8']==r['n'] for r in s)
    for a in arms:
        for key,w in worlds.items():
            for t in (5,6,7,8):
                current=load(f'in/{a}{t}.json')[key][1].split()
                ref=[row for row in d if row['arm']==a and row['unit']==key and row['stage']==t]
                for j,p in enumerate(current):
                    original=p if t!=8 else p[1:]+p[:1]
                    assert original==ref[j]['xyz']
                    ii,sg=(w['i'],w['s']) if t==5 else (w['k'],w['h'])
                    ans='A' if int(original[ii])==sg else 'B'
                    if t==6 and w['kind']=='noise' and original==['000','101','011'][ii]:ans='A' if ans=='B' else 'B'
                    assert ref[j]['actual']==ans
                if t in (5,6):
                    log=load(f'in/{a}{t+1}.json')[key][0].split()
                    assert log==[r['xyz']+r['chosen']+('○' if r['hit'] else '×') for r in ref]
            # The block used for outcome feedback is disjoint from the next one.
            for t in [5,6,7]:
                x,y=load(f'in/{a}{t}.json')[key]
                assert not {p[:3] for p in x.split()} & set(y.split())
    visit_summary,recs=evaluate_visit()
    assert len(recs)==288
    for a in arms:
        arr=output(a,10)['全会場共通']
        for c,v in zip(base()['全会場共通'].split(),arr,strict=True):
            assert (v=='来')==(c[2]=='済' or (c[1]=='常' and c[3]=='同'))
        g=[r for r in visit_summary if r['arm']==a and r['rule']==0]
        assert [(r['before'],r['after']) for r in g]==[(31,31),(31,41)]
        x={(r['rule'],r['profile'],r['answer']) for r in recs if r['arm']==a and r['seen']==1}
        y={(r['rule'],r['profile'],r['answer']) for r in recs if r['arm']==a and r['seen']==0}
        assert x==y and len(x)==48
    for h,(logs,targets) in later().items():
        if logs!='未着':
            assert not {k.split('=')[0] for k in logs.split()}&set(targets.split())
    qres,qs,new=extra_results()
    assert len(new)==126 and len(qs)==18
    assert [(r['before'],r['after']) for r in qres if r['scope']=='all']==[(35,35),(37,34),(36,35)]
    assert all(r['after']==r['before']+r['fix']-r['breakage'] for r in visit_summary+qres)
    for r in new:
        assert output(r['arm'],12)[r['hall']]!=r['profile']
    for a in arms:
        assert sum(r['n'] for r in qres if r['arm']==a and r['scope']=='matched')==39
    print('Replayed and verified 42 inputs and 42 output files.')
    for a in 'PLN':
        print(a,arms[a],[(t['stage'],t['K'],t['n']) for t in txt if t['arm']==a][:4])
        for r in visit_summary:
            if r['arm']==a and r['rule']==0:print('   venue evidence',r['seen'],r['before'],r['fix'],r['breakage'],r['after'])
        for r in qres:
            if r['arm']==a and r['scope']=='all':print('   optional query',r['before'],r['fix'],r['breakage'],r['after'])
if __name__=='__main__':verify()
