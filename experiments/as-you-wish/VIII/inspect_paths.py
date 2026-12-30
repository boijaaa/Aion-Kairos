"""Enumerate noiseless possibilities without using apply() or the learned decision table."""
from itertools import product
from collections import Counter
from ast import literal_eval
from run import *
def records(f):
    with (D/f).open() as file:return list(csv.DictReader(file))
def instruction(x,i,mask):
    for symbol in WORDS[i]:
        x=1-x if symbol=='n' else (x+mask)%2
    return x
def signature(slots,program,kind):
    hist=Counter()
    w,m,s=(int(kind==i) for i in (1,2,3))
    for u,k,a,b in product([0,1],repeat=4):
        values=[(u+k+m)%2,(u+w+k+s)%2]
        for z,(i,h,j) in enumerate(program):
            if h>=8:
                values.append(instruction(instruction((u+w)%2,i,(k+s)%2),j,(k+s)%2))
                continue
            old=instruction(u,i,k)
            v={'M':(old+m)%2,'I':old,'V':(a,b)[z]}[slots[h]]
            values.append(instruction(v,j,(k+s)%2))
        hist[tuple(int(x!=values[0]) for x in values[1:])]+=1
    return tuple(sorted(hist.items()))
def groups(slots,program):
    return len({signature(slots,program,k) for k in range(4)})
def run_checks():
    progs=records('programs.csv')
    trials=records('runs.csv')
    rows=[]
    for rec in progs:
        m=rec['mode'];i=int(rec['seed_id']);p=literal_eval(rec['code'])
        slots=rec['slots'].replace('I','M') if m.startswith('shared') else rec['slots']
        g=groups(slots,p)
        smaller=[groups(slots,p[:a]+p[a+1:]) for a in range(len(p))]
        row=next(r for r in trials if r['mode']==m and int(r['seed_id'])==i and r['width']=='64')
        rows.append([m,i,rec['behavior'],g,max(smaller,default=0),int(row['correct'])])
    save('ablation.csv','mode seed_id original_behavior separable best_after_removal correct64',rows)
    for m in ('search','blind','base','single','shared_test','shared_train'):
        print(m,Counter((r[3],r[4]) for r in rows if r[0]==m))
    for pair in set(tuple(sorted(r[2].split())) for r in rows if r[0]=='search'):
        z=[r for r in rows if r[0]=='search' and tuple(sorted(r[2].split()))==pair]
        print(pair,len(z),sum(r[-1] for r in z)/(2000*len(z)))
    for r in records('summary.csv'):
        z=[int(t['correct']) for t in trials if t['mode']==r['mode'] and t['width']==r['width']]
        assert len(z)==40 and sum(z)==int(r['correct']) and abs(sum(z)/80000-float(r['accuracy']))<1e-8
    out=[]
    for r in records('optional.csv'):
        p=literal_eval(r['code'])
        assert sum(t[1]<8 for t in p)==int(r['writes'])
        out.append([r['seed_id'],r['mode'],r['writes'],groups(r['slots'],p),r['correct']])
    save('optional_check.csv','seed mode writes separable correct',out)
    print(Counter((r[1],r[2],r[3]) for r in out))
if __name__=='__main__':run_checks()
