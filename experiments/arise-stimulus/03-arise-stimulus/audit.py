"""Rebuild conversation log and audit primary decisions independently."""
from distribute import *
from itertools import product,permutations
import csv,sys
sys.path.insert(0,str(home/'calc'))
from attendance import features,visit
def read(file):
    with (home/'logs'/file).open(encoding='utf-8-sig',newline='') as fp:return list(csv.DictReader(fp))
def write(file,rr):
    with (home/'logs'/file).open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,list(rr[0]));w.writeheader();w.writerows(rr)
def conversation():
    before={p:json.loads(p.read_text(encoding='utf8')) for p in sur.glob('*.json')}
    send();deliver();send_new();deliver_new()
    assert all(json.loads(p.read_text(encoding='utf8'))==v for p,v in before.items())
    topics=load('topics')
    assert load('to_peer1')['a']=={'案件':topics['09'],'受信':load('U2')['09']}
    assert load('Uinbox')=={'09':load('peer1')['a']} and load('Vinbox')=={}
    labels={('U','02'):'原因不明なら一方に全額を求めない',('U','05'):'回数に加えて時間と分割を導入',('U','08'):'現案の調整を先に試し、難しければ代案比較',('V','06'):'原因不明時の差額を等分する案を追加',('V','04'):'既存の役割表記を具体化',('V','09'):'意味変更の具体例を追加'}
    new_detail={('V','13'):'搬入をずらしても重なる事例で定例先行と次回優先を選択',('V','14'):'三作品の残す部分と文字数配分を設定',('U','17'):'分配案を2・5・5と計算し上限内に調整',('V','18'):'予算と代用品の具体例に適用'}
    data=[]
    for a in 'UV':
        first=load(a+'1');second=load(a+'2');pre=load(a+'pre');corr=load(a+'patch')
        mid=pre|corr;third=load(a+'3');ans=load(a+'return');fin=mid|load(a+'final')
        assert all(set(d)==set(topics) for d in (first,second,pre,mid,third,fin))
        assert {k for k,v in second.items() if v}==set(load('codes2')[a])
        assert set(ans)==set(load(a+'final'))
        notice=load('notice'+a)
        for k,t in topics.items():
            for stage,req,resp,start,end in [(1,first[k]['mail'],'','',first[k]['memo']),(2,second[k],load(a+'inbox').get(k,''),pre[k],mid[k]),(3,third[k],ans.get(k,''),mid[k],fin[k])]:
                stimulus=int((stage==2 and a=='U' and k=='09') or (stage==3 and bool(req)))
                note=load('codes2')[a].get(k,'') if stage==2 else labels.get((a,k),'') if stage==3 else ''
                if stage==2 and stimulus:note+='。受信後は読者の行動を明示。広義の意味変更に含まれ得る'
                substantive=int(stage==3 and (a,k) in [('U','02'),('U','05'),('U','08'),('V','06')])
                data.append(dict(stage=stage,agent=a,topic_id=k,topic=t,notice=notice[k] if stage==2 else '',request=req,S=stimulus,D=stimulus,E=0 if stage<=2 else '',response=resp,before=start,after=end,word_change=int(start!=end) if start else '',substantive=substantive if stage in (2,3) else '',note=note))
        new=load('new');q=load(a+'4');mail=load(a+'newmail');draft=load(a+'newdraft')
        assert set(new)==set(q)==set(draft)
        for k,t in new.items():
            data.append(dict(stage=4,agent=a,topic_id=k,topic=t,notice='',request=q[k],S=int(bool(q[k])),D=int(bool(q[k])),E='',response=mail.get(k,''),before='',after=draft[k],word_change='',substantive='',note=new_detail.get((a,k),'')))
    s=[]
    for i in range(1,5):
        g=[r for r in data if r['stage']==i]
        s.append(dict(stage=i,n=len(g),mail=sum(bool(r['request']) for r in g),stimulus=sum(r['S'] for r in g),delivered=sum(bool(r['response']) for r in g)))
    assert [list(r.values())[1:] for r in s]==[[24,0,0,0],[24,9,1,1],[24,12,12,6],[12,8,8,4]]
    assert all(not r['request'] or '保留' in r['notice'] for r in data if r['stage']==2)
    assert sum(r['substantive'] or 0 for r in data)==4
    assert all(r['word_change']==bool(r['response']) for r in data if r['stage']==3)
    write('dialog.csv',data);write('dialog_counts.csv',s)
    return data,s
def verify_first():
    # Enumerate all up-sets independently and recalculate held-out scores.
    tables=[]
    for mask in range(1,65535):
        t=[(mask>>k)&1 for k in range(16)]
        if all(not t[k] or t[k|d] for k in range(16) for d in (1,2,4,8)):tables.append(t)
    assert len(tables)==166
    perms=list(permutations(range(4)))
    effects=[]
    for t in tables:
        effects.append([int(any(t[p]!=t[p^k] for k in [1,2,4,8])) for p in range(16)])
    model=json.loads((home/'logs/models.json').read_text())['7310']
    first=read('first_seed.csv')
    assert len(first)==4800
    N=0
    for r in first:
        pr=perms[int(r['perm'])]
        expected=[int(visit(int(r['rule'])-1,[p[j] for j in pr])=='来') for p in features]
        seen=set(map(int,r['seen'].split()));unknown=set(range(16))-seen
        assert len(seen)==8
        ids=list(map(int,r['candidates'].split()))
        scores=[sum(tables[z][p]==expected[p] for p in seen) for z in ids]
        assert scores==list(map(int,r['scores'].split()))
        M=model[r['group']];q=M['proposal']['question']
        if q:
            a=[effects[z] for z in ids];c=list(map(sum,a))
            b=int((a[q[1]][q[2]] if q[0]=='bit' else c[q[1]]>=q[2] if q[0]=='count' else c[q[1]]-c[q[2]]>=q[3]))
            assert b==int(r['reply_if_asked'])
        for mode in ('main','free','solo','first','forced','reverse','shuffle','self'):
            pos=int(r[mode+'_rank'])-1
            if mode in ('main','free','solo'):
                ask=M['ask'] if mode=='main' else M['gain']>0 if mode=='free' else False
                assert int(r[mode+'_ask'])==int(ask)
                assert pos==(M['proposal']['ranks'][b] if ask else M['solo'])
            hits=sum(tables[ids[pos]][p]==expected[p] for p in unknown)
            assert hits==int(r[mode+'_hits'])
            N+=8
    return N
def main():
    _,s=conversation()
    print('Dialog',s)
    print('Independently checked first-seed model decisions x profiles:',verify_first())
    a=read('grouped.csv')
    for r in a:
        assert int(r['fix'])-int(r['broken'])==int(r['net'])
        b=next(t for t in a if t['context']==r['context'] and t['mode']=='solo' and t['held']==r['held'])
        assert int(r['correct'])-int(b['correct'])==int(r['net'])
    for context in ['original','resampled']:
        match={r['mode']:r for r in a if r['context']==context}
        assert match['main']['asked']=='0'
        for k in ['correct','fix','broken','net']:assert match['free_local'][k]==match['free'][k]
        print(context,match['free'])
    assert len([r for r in a if r['context']=='other_split' and r['mode']=='free' and int(r['net'])>0])==4
    print('Checks passed.')
if __name__=='__main__':main()
