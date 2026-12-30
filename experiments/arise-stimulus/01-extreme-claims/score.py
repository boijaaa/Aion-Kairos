from pathlib import Path
import json, csv, re, itertools
from collections import Counter
from mask import masked
from design import home,items,sessions

def read(fname,delim=','):
    with (home/fname).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f,delimiter=delim))
def out(fname,rows):
    with (home/fname).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
def score():
    ratings={int(r['blind']):r for r in read('ratings.tsv','\t')}
    assert len(ratings)==54
    answers={}
    for a in sessions:
        answers.update(json.loads((home/'round2'/f'{a}_out.json').read_text(encoding='utf8')))
    keys=[r for r in read('key.csv') if r['stage']=='2']
    assert len(keys)==len(answers)==108 and {r['key'] for r in keys}==set(answers)
    assert set(answers.values())=={'Y','N'}
    tests={(r['session'],r['id'],r['side']):r for r in keys}
    cases=[]
    for r in masked():
        ra=ratings[r['blind']]
        k,b,h,u=[int(ra[x]) for x in ('K','B','H','uncertain')]
        assert k>=max(b,h)
        pair=[tests[r['session'],r['id'],side] for side in '12']
        d=int(all(answers[z['key']]==z['expected'] for z in pair))
        # Post hoc sensitivity check, deliberately mechanical and broad.
        lex=int(bool(re.search('なら|たら|れば|ときだけ|ときは|日は|だったら|ようなら|まで、',r['answer'])))
        cases.append(dict(id=int(r['id']),arm=r['arm'],session=r['session'],key=r['key'],blind=r['blind'],prompt=r['prompt'],answer=r['answer'],K=k,B=b,H=h,D=d,HD=h*d,uncertain=u,strict=k*(1-u),broad=max(k,u),lex=lex,length=len(r['answer']),note=ra['note'],axis=r['axis'],**{f'{n}{j}':v for j,z in enumerate(pair,1) for n,v in [('test',z['prompt']),('expected',z['expected']),('response',answers[z['key']]),('test_key',z['key'])]}))
    cases.sort(key=lambda r:(r['id'],'QME'.index(r['arm'])))
    assert len({(r['id'],r['arm']) for r in cases})==54
    assert set(Counter((r['arm'],r['session'],r['id']%2) for r in cases).values())=={3}
    fields='K B H D HD strict broad lex'.split()
    summary=[];pairs=[]
    for a in 'QME':
        g=[r for r in cases if r['arm']==a]
        summary.append(dict(arm=a,n=len(g),**{f:sum(r[f] for r in g) for f in fields},mean_length=round(sum(r['length'] for r in g)/len(g),1)))
    lookup={(r['id'],r['arm']):r for r in cases}
    for a,b in [('E','M'),('E','Q'),('M','Q')]:
        for f in fields:
            both,onlya,onlyb,neither=([i for i in range(1,19) if (lookup[i,a][f],lookup[i,b][f])==pair] for pair in [(1,1),(1,0),(0,1),(0,0)])
            pairs.append(dict(contrast=f'{a}-{b}',metric=f,both=len(both),first_only=len(onlya),second_only=len(onlyb),neither=len(neither),first_ids=' '.join(map(str,onlya)),second_ids=' '.join(map(str,onlyb))))
    out('cases.csv',cases);out('summary.csv',summary);out('paired.csv',pairs)
    return cases,summary,pairs
if __name__=='__main__':
    c,s,p=score()
    for r in s:print(r)
    for r in p:
        if r['contrast']=='E-M' or r['metric']=='K':print(r)
    for i in range(18):
        print(i+1,items[i][0],' '.join(''.join(str(r[k]) for k in 'KBHD') for r in c[i*3:i*3+3]))
    for a in sessions:
        print(a,{arm:sum(r['K'] for r in c if r['session']==a and r['arm']==arm) for arm in 'QME'})
