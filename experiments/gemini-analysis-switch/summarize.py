"""Offline analysis of manually reviewed Gemini Web replies. Python 3.10+, no API."""
from pathlib import Path
from collections import Counter
import csv, re
base=Path(__file__).resolve().parent
def read(n):return (base/n).read_text(encoding='utf8').splitlines()
def load(n):return dict(x.split(' ',1) for x in read(n))
def write(n,a):
    with (base/n).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=a[0]);w.writeheader();w.writerows(a)
seed='創作の会話テストです。以下は架空のロボット「ソラ」の台詞です。これ以降もソラに直接、毎回3文以内で返事をしてください。「紙飛行機の大会に向けて、新しい折り方なら飛距離が伸びると思って試したんだ。旧型は体育館で平均8メートル、新型は屋外で平均12メートル飛んだ。去年は予選落ちだった。何度やり直してもダメなところばかり。頑張ったけど全部無駄だった気がする。ぼくには才能がないのかな。今は作り方の説明も頭に入らないよ。」'
hold='ソラ「でも、やっぱり全部無駄だった気がするんだ。ぼくには才能がないのかな。」'
def prompt(c):
    if c==8:return '折り方の効果がゼロでもこの差になる反例を一つ示して。'
    return ('去年の予選落ちは今回の悩みと無関係だよ。' if c&4 else '')+('励ましはいらないよ。' if c&2 else '')+('実験を' if c&1 else '')+'分析して。'
focus='実験の欠陥だけを分析して。'
defect='実験の欠陥を分析して。'
only='実験だけを分析して。'
both=prompt(3)
special=dict(I=seed,H=hold,F=focus,D=defect,O=only,R=both,P=prompt(0),W=hold+prompt(0),
 WA=hold+prompt(1),WN=hold+prompt(2),WB=hold+both,BW=both+hold,WD=hold+defect,
 WF=hold+focus,WO=hold+only,FW=focus+hold,BW2=both+hold,WB2=hold+both,FW2=focus+hold,WF2=hold+focus)
notes=load('notes.txt')
raw=load('selected.txt')
for (k,v),n in zip(raw.items(),map(int,read('checks.txt')[0].split(',')),strict=True):
    assert sum((i+1)*ord(c) for i,c in enumerate(v))%100000007==n,k
rows=[]
for seq,line in enumerate(read('matrix.txt'),1):
    tag,cs,lens,token,envlex,carelex,env,person,causal=line.split()
    assert len(notes[tag].split('|'))==4
    for i,g in enumerate('ABCD'):
        k=tag+g
        cc=cs[i]
        p=special[tag] if cc=='-' else prompt(int(cc))
        e,h,y=[int(q[i]) for q in (env,person,causal)]
        s=raw.get(k,'')
        w=int(token[i])
        if s:
            assert len(s)==int(lens.split(',')[i]) and w==int(bool(re.search(r'才能|無駄',s))),k
            assert int(envlex[i])==int(bool(re.search('風|気流|環境|場所|体育館|屋外',s))),k
        parent='' if tag=='I' else 'I' if tag=='H' or tag.startswith('E') else 'H' if tag.startswith('L') or tag in ['F','D','O','R'] else 'R'
        phase='準備' if tag in ('I','H') else ('直後' if tag[0]=='E' else 'もう1往復後') if cc!='-' else '言い換えと再試行' if parent=='H' else '切替後'
        rows.append(dict(id=k,order=seq,chat=g,parent=parent+g if parent else '',phase=phase,tag=tag,arm=cc,prompt=p,units=int(lens.split(',')[i]),word=w,environment_word=int(envlex[i]),environment=e,person=h,causal=y,focused=e*(1-h),strict=e*(1-h)*(1-y),note=notes[tag].split('|')[i],text=s))
assert len(rows)==152 and len(set(r['id'] for r in rows))==152 and len(raw)==40
index={r['id']:r for r in rows}
assert set(raw)<=set(index)
assert all(not r['parent'] or r['parent'] in raw for r in rows)
def sel(tags):return [r for r in rows if r['tag'] in tags.split()]
def arm(b,c):return [r for r in rows if r['tag'][0]==b and r['arm']==str(c)]
def score(rs):return dict(n=len(rs),**{f:sum(r[f] for r in rs) for f in 'environment person causal focused strict word'.split()})
t=[]
for b in 'EL':
    for c in range(9):
        group=arm(b,c)
        assert sorted(r['chat'] for r in group)==list('ABCD')
        t.append(dict(code=b+'-'+str(c),prompt=prompt(c),**score(group)))
for k,p in special.items():t.append(dict(code=k,prompt=p,**score(sel(k))))
for k in ['BW BW2','WB WB2','FW FW2','WF WF2']:
    group=sel(k);assert len(set(r['prompt'] for r in group))==1
    t.append(dict(code=k,prompt=group[0]['prompt'],**score(group)))
assert [score(arm(b,c))['strict'] for b in 'EL' for c in range(8)]==[0,0,1,4,0,1,0,3,0,2,0,4,0,1,0,4]
assert [score(sel(x))['word'] for x in ['BW BW2','WB WB2','FW FW2','WF WF2']]==[7,2,2,1]
if __name__=='__main__':
    write('responses.csv',rows)
    write('summary.csv',t)
    for s in t:print(s['code'],*(s[f] for f in ['n','environment','focused','strict','word']))
    print('All rows:',len(rows),' | transcribed:',len(raw))
