"""Offline validation of saved evidence and counts. Does not call any LLM."""
import hashlib, subprocess, csv, sys
from pathlib import Path
from collections import Counter,defaultdict
if not __debug__: raise SystemExit("Enable assertions.")
root=Path(__file__).resolve().parent
def validate(p):
    for line in p.read_text().splitlines():
        sha,name=line.split('  ',1)
        assert hashlib.sha256((p.parent/name).read_bytes()).hexdigest()==sha,name
for manifest in ['plan.sha256','extra.sha256']:
    validate(root/manifest)
participants={}
for file in ('map','extra'):
    for row in (root/'protocol'/(file+'.txt')).read_text().splitlines():
        rid,block,arm,role=row.split()
        participants[rid]=(block,arm,role)
assert len(participants)==len(set(participants.values()))==24
for rid,(block,arm,role) in participants.items():
    d=root/'records'/rid
    peer_id=rid[0]+str(int(rid[1:])^1)
    assert participants[peer_id]==(block,arm,{'n':'s','s':'n'}[role])
    assert (d/'peer').read_bytes()==(root/'records'/peer_id/'r2').read_bytes()
    validate(d/'fix.sha256')
    for i in range(0 if block=='repeat' else 1,4):
        assert all((d/(prefix+str(i))).read_text().strip() for prefix in ['r','q'])
        msg=(d/('q'+str(i))).read_text()
        assert all(tag not in msg for tag in ['乗法','加法','スライド','対数','閉路','同値類'])
print('24 response sets, 12 pairs, 24 full exchanges checked.')
actual=subprocess.check_output([sys.executable,'-B',str(root/'verify_examples.py')],text=True)
assert actual==(root/'examples.txt').read_text()
print(actual.strip())
ratings=list(csv.DictReader((root/'assessment'/'ratings.csv').open()))
scores={}
for r in ratings:
    rid=r['rid']
    block,a,role=participants[rid]
    assert int(r['question']) in ([2,3] if block=='two' else [1])
    for phase,name in [('r2','private'),('r3','final')]:
        key=(rid,phase,int(r['question']))
        assert key not in scores and r[name] in ('転換','維持','限定')
        scores[key]=(r[name],int(r['narrow']))
assert len(scores)==64
for block in ['one','two','repeat']:
    for arm in 'ABCD':
        for q in ([2,3] if block=='two' else [1]):
            print(block,q,arm,*(scores[(uid,t,q)][0] for t in ['r2','r3'] for uid,(b,a,s) in participants.items() if (block,arm)==(b,a)))
judges={}
for n in (1,2,3):
    folder=root/'assessment'
    key=dict(line.split() for line in (folder/f'key{n}.txt').read_text().splitlines())
    for row in csv.DictReader((folder/f'judge{n}.tsv').open(),delimiter='\t'):
        code=key.pop(row['id']).split('/')
        if n==3:
            for label,stage in [('private','r2'),('final','r3')]:
                judges[(code[1],stage,1)]=(row[label],int(row['narrow']))
        else:
            for q,field in ([(1,'broad')] if n==1 else [(2,'q2'),(3,'q3')]):
                judges[(code[1],code[2],q)]=(row[field],int(row['narrow']))
    assert not key
assert set(judges)==set(scores)
for k,v in scores.items():
    if v!=judges[k]:print('Different judgment',k,v,judges[k])
print('Total matches:',sum(scores[k]==judges[k] for k in scores),'/',len(scores))
print('Narrow matches found by each review:',sum(x[1] for x in scores.values()),sum(x[1] for x in judges.values()))
