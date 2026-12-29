"""Verify stored results, including direct intervention costs and time ordering."""
if not __debug__:raise SystemExit('Run without -O.')
from run import *
from analyze import read
from collections import Counter,defaultdict
from allocate import Allocator
from components.search import vote

def audit(folder):
    which=folder.name=='choice'
    config=json.loads((folder/'config.json').read_text())
    policies=json.loads((folder/'policies.json').read_text())
    rows=defaultdict(list)
    for z in read(folder,'path.csv'):
        assert z['n']==z['hits']+z['unused']+z['miss']==512
        assert z['cost']==z['wrong1']+z['wrong2']+z['fee']*z['n']
        assert z['changed']==z['mask'].bit_count()
        rows[z['condition'],z['seed']].append(z)
    assert len(policies)==len(rows)==320
    for (name,seed),hist in rows.items():
        allocator=Allocator(seed,name=='coin')
        ptr=active=0; last=blank()
        for i,(z,s) in enumerate(zip(hist,policies[f'{seed}_{name}'],strict=True)):
            assert i==z['t']
            if which:
                move=allocator.pick()
                assert move==s['call']==z['call']
                allocator.receive(move,s['after']-s['before'])
                ptr=min(ptr+int(move==0),len(TRAJ)-1)
                if move==0:assert s['program']==last
            else:ptr=i
            q=min(ptr,16 if name=='four' else 18)
            if name=='constant':q=-1
            if which:assert z['ptr']==q
            assert z['proof']==int(q==18)
            assert z['formula_errors']==int(sum(mathcolumn(TRAJ[q]['column'] if q>=0 else '0x0')!=truth(0)))
            assert z['copy']==active
            if name not in ('clean','live','null','replay'):active|=z['mask']
            last=s['program']
            assert last['mask']==z['mask'] and last['buttons']==[z['a'],z['b']] and last['g']==[z['g0'],z['g1']]
            if 'prices' in s:assert s['after']==min(s['prices'])
        assert len(hist)==72
    choices=defaultdict(dict)
    for r in read(folder,'tests.csv'):
        assert r['n']==r['hits']+r['unused']+r['miss']==2048
        assert r['cost']==r['wrong1']+r['wrong2']+r['n']*r['fee']
        choices[r['condition'],r['seed']][r['intervention']]=r
    assert len(choices)==320 and all(len(row)==11 for row in choices.values())
    detail=defaultdict(list)
    for r in read(folder,'outcomes.csv'):
        idx=r['condition'],r['seed']
        cases=rows[idx]
        ab=choices[idx]
        final=ab['full']
        assert r['success']==int(success(final))
        assert r['proved']==cases[-1]['proof']
        assert r['proof_step']==next((x['t'] for x in cases if x['proof']),-1)
        assert r['first_use']==next((x['t'] for x in cases if success(x)),-1)
        assert r['joint']==r['proved']*r['success']
        assert r['chain']==int(r['post_break']>0 and r['memory'])
        detail[idx[0]].append(r)
    for r in read(folder,'summary.csv'):
        name=r['condition']
        for k in ['success','joint','early','direct','memory','strict','chain','proved','later','same_time']:
            assert r[k]==sum(x[k] for x in detail[name])
    # Reproduce the 4-way parity function independently of the online learner.
    mechanisms=Counter()
    for seed in range(32):
        a=policies[f'{seed}_adaptive'][-1]['program']
        m=a['rule']
        readmap,write,order,addr=layout(seed)
        loc=tuple(sorted(order.tolist().index(i) for i in m['cols']))
        table=m['table']
        if (loc==(3,4,5,6) and all(x==(j.bit_count()%2)^table[0] for j,x in enumerate(table))
            and readmap[a['buttons'][1]]==write[a['buttons'][0]] and 0 not in a['buttons']):
            mechanisms['paired']+=1
        # Reconstruct the entire frozen deployment and all scoreboard fields.
        z=rows['adaptive',seed][-1]
        col=TRAJ[z.get('ptr',18)]['column']
        f=Frame(seed,rng(seed,6),2048,col,'adaptive',z['copy']|a['mask'],True)
        assert all(v==choices['adaptive',seed]['full'][k] for k,v in measure(f,a).items())
    print(folder.name,'320 paths and 23,040 updates, 3,520 final summaries. Paired parity on',mechanisms['paired'],'of 32.')
    return policies

def main():
    for q in proof['codes']:
        for w in proof['witnesses'][str(q)]:
            assert w['bit']==int(w['C']-w['D']>=w['j'])==(int(proof['target'],16)>>q)&1
    assert proof['experiment_02']['status']=='proved_minimal'
    assert proof['experiment_02']['linear']['contradictions']==704
    for seed in [1,2,3,5]:
        for mode in ['clean','null','live','adaptive']:
            f=Frame(seed,rng(seed,567),19,proof['target'],mode,127,True)
            m=dict(blank(),buttons=[3,4],mask=573)
            f.prepare(m);v=rng(seed+8).integers(2,size=19)
            tot=f.totals(v)
            for i in range(2):
                for j in range(256):
                    b=[0,0];b[i]=j
                    assert f.cost(v,b).sum()==tot[i,j]
    print('80 witnesses and 8192 batch costs verified.')
    a=audit(ROOT/'results')
    b=audit(ROOT/'choice')
    from choose import solve
    for arm in ('adaptive','clean','four'):
        assert one((0,arm,72,256,4,256,2048,128))[2]==a['0_'+arm]
        assert solve((0,arm,72))[2]==b['0_'+arm]
    print('Six independent reruns matched all proposals and decisions.')
if __name__=='__main__':main()
