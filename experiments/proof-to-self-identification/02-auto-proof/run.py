"""Run the experiments from source, without a previous run's answers."""
from pathlib import Path
import argparse, hashlib,json,csv,random
from collections import Counter
import controller, distance
from solver import runner
from task import Task
from verify import verify_one,check
ROOT=Path(__file__).resolve().parent

def write(path,item):
    path.write_bytes((json.dumps(item,indent=2,ensure_ascii=False,sort_keys=True)+'\n').encode('utf8'))

def launch(folder):
    for entry in json.loads((ROOT/'sources.json').read_text(encoding='utf8')):
        check(hashlib.sha256((ROOT/entry['file']).read_bytes()).hexdigest()==entry['sha256'],'upstream mismatch')
    solve=runner()
    smt=folder/'smt'
    smt.mkdir(exist_ok=True,parents=True)
    dist=distance.certify(solve,smt)
    write(folder/'distance.json',dist)
    data={}
    rows=[]
    def attempt(key,mode='any',width=10,initial=4,order=None,audit=True,grow=True,store=False):
        if order is None: order=list(range(8))
        dest=smt/key if store else None
        if dest: dest.mkdir(exist_ok=True)
        job=Task(mode,order,width,solve,dest)
        result=controller.run(job.pool,job.ask,job.challenge,start=initial,audit=audit,
                              more=job.more if grow else None)
        result.update(mode=mode,order=order,width=width,width_end=job.width,
                      bfs_lookups=job.calls,diagnostic_reads=job.scanned)
        result['checked']=verify_one(result,solve)
        data[key]=result
        events=Counter(e['action'] for e in result['records'])
        row=dict(test=key,status=result['status'],verified=result['checked'],
                 start=initial,limits='/'.join(map(str,result['levels'])),
                 gates=result.get('candidate',{}).get('gates',''),lower=result.get('lower',''),
                 width=width,width_end=job.width,observed=len(result['observations']),
                 split=events['split'],counterexamples=events['universal_check']-int(result['status'].startswith('proved')),
                 neighbors=events['neighbor'],bfs_lookups=job.calls,diagnostic_reads=job.scanned)
        rows.append(row)
        if store: print(key,row,flush=True)
    attempt('main',store=True)
    attempt('no_audit',audit=False,store=True)
    attempt('missing_input',order=[0,1,None,3,4,5,6,7],store=True)
    modes=['any','longest','low','mixed']
    for mode in modes[1:]: attempt(mode,mode,store=True)
    for mode in modes:
        for initial in (1,2,3): attempt(mode+'_start'+str(initial),mode,initial=initial)
    for w in range(3,10):
        for grow in (False,True):
            attempt(('widen_' if grow else 'frozen_')+str(w),width=w,grow=grow,store=(w==3 or w==8))
    for seed in range(24):
        order=random.Random(seed).sample(range(8),8)
        for mode in modes: attempt('perm_'+mode+'_'+str(seed).zfill(2),mode,order=order)
    write(folder/'traces.json',data)
    write(folder/'main.json',data['main'])
    with (folder/'scores.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print('Runs',len(rows),dict(Counter(r['verified'] for r in rows)))
    from certificate import generate,prove
    from audit import audit
    stats=generate(folder)
    saved=json.loads((folder/'linear.json').read_text(encoding='utf8'))
    check(prove(data['main'],saved)[1]==stats,'linear check')
    print('Linear proof',stats)
    write(folder/'mutants.json',audit(folder))
    return data

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=ROOT/'results')
    o=p.parse_args().out
    launch(o)
