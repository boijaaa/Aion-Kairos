from laboratory import *
from experiment import table,write,check
from evolve import evolve
import csv
from statistics import mean,median
from math import prod
TRIALS=32

def incidence(rows):
    accepted=[]
    for r in rows:
        bits=int(r['accepted_hex'],16)
        accepted.append(tuple(i for i in range(257) if (bits>>i)&1))
    return accepted

def hits(tasks):
    # Compute every successful syntactic position to support budget matching.
    # Full-cube tasks only. This index is never exposed to the optimizer.
    ranks=[defaultdict(list) for _ in tasks]
    for i,(_,_,v,m) in enumerate(tasks):
        if v in BASE:ranks[i][ORIGINAL].append(BASE[v])
    for j,pair in enumerate(WIRES):
        zones=bank_for(pair,ALL)
        full=(1<<len(PRE))-1
        for i,(_,_,t,m) in enumerate(tasks):
            seq=[(0,full)]
            for k,(z,idx) in enumerate(zones):
                val=t&z
                bits=(full if not val else 0,idx.get(z^val,0),idx.get(val,0),full if val==z else 0)
                seq=[(a+(b<<(2*k)),c&d) for a,c in seq for b,d in enumerate(bits) if c&d]
                if not seq:break
            for f,w in seq:
                while w:
                    h=w&-w
                    ranks[i][f].append(j*len(PRE)+h.bit_length()-1)
                    w-=h
    return ranks

class Batch:
    def __init__(self,ids,accepted):
        self.n=len(ids)
        self.cover=[sum((a in accepted[i])<<p for p,i in enumerate(ids)) for a in range(257)]
    def failures(self,genome):
        seen=self.cover[ORIGINAL]
        for x in genome:seen|=self.cover[x]
        return self.n-seen.bit_count()
    def score(self,g):return self.n-self.failures(g)

def matched(seed,indices):
    # Same random rank order on syntactic positions in each new configuration.
    r=Random(seed+771)
    order=r.sample(range(len(PRE)*len(WIRES)),len(H))
    lookup={v:i for i,v in enumerate(order)}
    sh=list(range(len(H)));r.shuffle(sh)
    maps=[]
    for per_task in indices:
        maps.append({a:min((sh[i] if a==ORIGINAL else lookup.get(i,len(H))) for i in values)
                       for a,values in per_task.items()})
    def pack(ids):
        # Lazy count lookup by action set size. Exactly 31480 candidate slots.
        @lru_cache(None)
        def mask(a,budget):
            return sum((maps[i].get(a,len(H))<budget)<<p for p,i in enumerate(ids))
        def score(g):
            qs=(ORIGINAL,)+tuple(g)
            k,q=divmod(len(H),len(qs))
            seen=0
            for b,a in enumerate(qs):seen|=mask(a,k+int(b<q))
            return seen.bit_count()
        return score
    return pack

def main(out):
    rows=list(csv.DictReader((out/'full/attempts.csv').open(encoding='utf8')))
    accepted=incidence(rows)
    tasks=taskset()
    check(len(tasks)==len(rows)-1)
    for t,r in zip(tasks,rows):check(t[2]==int(r['target_hex'],16))
    train=[i for i,t in enumerate(tasks) if t[0]=='train']
    test=[i for i,t in enumerate(tasks) if t[0]=='test']
    # Exploratory follow-up after observing the original transfer failure.
    demo=[]; fresh=[]
    for f in ('majority','alternating'):
        sel=[i for i,t in enumerate(tasks) if t[1]==f]
        demo+=sel[:16];fresh+=sel[16:]
    indices=hits(tasks)
    for i,row in enumerate(indices):check(set(row)==set(accepted[i]))
    bat={k:Batch(ids,accepted) for k,ids in dict(train=train,test=test,all_new=demo+fresh,
          fresh=fresh,replay=train+demo,extra=demo,tri=[len(tasks)]).items()}
    summary=[];logs={}
    for seed in range(TRIALS):
        learned,tr=evolve(seed,bat['train'].failures)
        flag,lf=evolve(seed,lambda g:int(bat['train'].failures(g)>0))
        # Same number of random edits, feedback independent of content.
        rng=Random(1117+seed)
        random_reward,noise=evolve(seed,lambda g:rng.randrange(len(train)+1))
        blind=tuple(sorted(Random(3199+seed).sample(range(256),len(learned))))
        back,lr=evolve(seed+420,bat['replay'].failures,learned)
        forget,lg=evolve(seed+420,bat['extra'].failures,learned)
        stable,ls=evolve(seed+420,bat['extra'].failures,learned,prefer_short=False)
        pack=matched(seed,indices)
        limited_train=pack(train);limited_test=pack(test)
        fixed,lt=evolve(seed,lambda g:len(train)-limited_train(g))
        summary.append(dict(seed=seed,contents='/'.join(map(str,learned)),size=len(learned),
                train=bat['train'].score(learned),test=bat['test'].score(learned),
                one_bit=bat['test'].score(flag),random_equal=bat['test'].score(blind),
                noise=bat['test'].score(random_reward),all_new=bat['all_new'].score(learned),
                triangle=bat['tri'].score(learned),transfer_same_budget=limited_test(learned),
                learn_same_budget=limited_test(fixed),budget_genome='/'.join(map(str,fixed)),
                after_new=bat['fresh'].score(back),after_old=bat['test'].score(back),
                no_replay_new=bat['fresh'].score(forget),no_replay_old=bat['test'].score(forget),
                stable_old=bat['test'].score(stable),stable_new=bat['fresh'].score(stable),last_change=tr[-1][0],replay_size=len(back)))
        logs[seed]=dict(full=tr,flag=lf,replay=lr,no_replay=lg,limited=lt,noise=noise,stable=ls)
    table(out/'evolution.csv',summary)
    write(out/'edits.json',logs)
    stats={k:dict(mean=mean(v),lo=min(v),hi=max(v),median=median(v)) for k in summary[0]
           if k not in ['contents','budget_genome','seed'] for v in [[row[k] for row in summary]]}
    write(out/'means.json',stats)
    print(json.dumps(stats))
if __name__=='__main__':
    import sys
    main(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'results')
