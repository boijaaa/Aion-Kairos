"""Check trigger and trials using only logged observations and scalar arithmetic."""
import csv,math
from pathlib import Path
D=Path(__file__).resolve().parent
def read(f):
    with (D/f).open() as f:return list(csv.DictReader(f))
def run():
    r=read('trace.csv'); events=read('events.csv')
    assert len(r)==4200
    cases=[]
    for i in range(40):
        z=[t for t in r if t['scene']=='blocked' and int(t['id'])==i and int(t['t'])>=int(t['switch'])]
        k=int(z[0]['value_index'])
        old=[float(t['p'+str(k)]) for t in z[:7]]
        actual=[float(t['y'+str(k)]) for t in z[:7]]
        assert all(a>b for a,b in zip(old[:4],actual[:4]))
        alt=sum(actual[:4])/4
        assert all(abs(alt-y)<abs(x-y) for x,y in zip(old[4:],actual[4:]))
        ev=[t for t in events if t['scene']=='blocked' and int(t['id'])==i and int(t['index'])==k]
        assert [a['action'] for a in ev]==['test','adopt']
        assert [int(a['t'])-int(a['switch'])+1 for a in ev]==[4,7]
        assert all(math.isclose(alt,float(a['estimate']),abs_tol=1e-12) for a in ev)
        assert all(float(t['used'])==alt and int(t['active'])==0 for t in z[7:])
        assert all(int(t['old_active'])==1 for t in z)
        cases.append([i, sum(old[:4])/4,alt, sum(actual[4:])/3,len(z)-7])
    with (D/'audit.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow('id expected_first4 actual_first4 actual_next3 skipped'.split());w.writerows(cases)
    print('checked',len(cases),'mean expected, actual, next',*[sum(t[k] for t in cases)/40 for k in range(1,4)])
    print('nonpositive',sum(t[2]<=0 for t in cases),'skipped',sum(t[4] for t in cases))
    print('min,max',min(t[2] for t in cases),max(t[2] for t in cases))
    for sc in ('blocked','route','both','duration','stable'):
        z=[t for t in r if t['scene']==sc and int(t['t'])>=int(t['switch'])]
        assert len(z)==546
        print(sc,sum(int(a['active']) for a in z),sum(int(a['old_active']) for a in z))
if __name__=='__main__':run()
