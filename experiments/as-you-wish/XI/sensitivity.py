"""Replay the untouched X trial gains with altered evidence requirements, before any feedback from a revision."""
from investigator import Investigator
from verify import read
import csv
data=read('steps.csv')
rows=[]
for w,h in ((3,2),(4,3),(6,4)):
    for condition in ('recorded','neutral'):
        for i in range(40):
            agent=Investigator(1,w,h)
            z=[r for r in data if int(r['id'])==i and r['scene']=='blocked' and int(r['step'])>=int(r['switch'])]
            started=changed=0
            for t,r in enumerate(z,1):
                e=float(r['expected'])
                a=float(r['refit'])-float(r['after']) if condition=='recorded' else e
                for _,s,y in agent.observe([(e,a)]):
                    if s=='test' and not started:started=t
                    if s=='adopt':changed=t
            rows.append([w,h,condition,i,started,changed])
        print(w,h,condition,sum(a[-1]>0 for a in rows[-40:]),set(a[-1] for a in rows[-40:]))
with open('sensitivity.csv','w',newline='') as f:
    c=csv.writer(f);c.writerow('window hold setting id test adopt'.split());c.writerows(rows)
