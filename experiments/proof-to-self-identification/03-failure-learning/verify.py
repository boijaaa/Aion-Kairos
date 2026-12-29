"""Re-evaluate selected operators with a pointwise Boolean interpreter."""
import json,csv,ast,sys
from pathlib import Path
from laboratory import *
from experiment import check,write,table
from evolve import evolve

def interp(node,q):
    if isinstance(node,ast.Name):return (q>>int(node.id[1:]))&1
    a=interp(node.left,q); b=interp(node.right,q)
    check(isinstance(node.op,(ast.BitAnd,ast.BitOr)))
    return a&b if isinstance(node.op,ast.BitAnd) else a|b

def validate(target,mask,op,idx,wire):
    node=ast.parse(H[idx][1],mode='eval').body
    for q in range(256):
        if not (mask>>q)&1: continue
        r=interp(node,q)
        if op!=ORIGINAL:
            a,b=wire
            r=(op>>(((q>>a&1)<<2)|((q>>b&1)<<1)|r))&1
        check(r==(target>>q&1))

def main(out):
    tasks=taskset()
    # A mismatch of these sorted co-occurrence counts suffices to rule
    # out a permutation of input names across the original three splits.
    fingerprints=defaultdict(set)
    for split,f,v,_ in tasks:
        fprint=(v.bit_count(),tuple(sorted((v&x).bit_count() for x in X)),
          tuple(sorted((v&x&y).bit_count() for x,y in combinations(X,2))))
        fingerprints[fprint].add(split)
    check(all(len(a)==1 for a in fingerprints.values()))
    tests=[i for i,(s,*_) in enumerate(tasks) if s=='test']
    hold=[i for i,(s,*_) in enumerate(tasks) if s=='novel']
    trace=json.loads((out/'edits.json').read_text())
    feedback=json.loads((out/'full/feedback.json').read_text())
    lossm=[int(s,16) for s in feedback['rejected_configurations_hex']]
    def observe(g):
        mask=(1<<ORIGINAL)|sum(1<<i for i in g)
        return sum((x&mask)==mask for x in lossm)
    for seed,log in trace.items():
        g,tr=evolve(int(seed),observe)
        check(json.loads(json.dumps(tr))==log['full'])
    operators=set(i for log in trace.values() for i in log['full'][-1][1])
    tr,raw=triangle()
    tasks.append(tr)
    hits=grade(tasks)
    successes=0
    for task,bank in zip(tasks,hits):
        for a in operators|{ORIGINAL}:
            if a not in bank:continue
            _,idx,*wire=bank[a]
            validate(task[2],task[3],a,idx,wire)
            successes+=1
    def solve(i,genes):
        return int(bool(set(hits[i])&(set(genes)|{ORIGINAL})))
    rows=[]
    genome=trace['0']['full'][-1][1]
    for removed in [None,*genome]:
        left=set(genome)-{removed}
        rows.append(dict(remove=removed,test=sum(solve(i,left) for i in tests),novel=sum(solve(i,left) for i in hold),
            triangle=solve(-1,left),**{lab:sum(solve(i,left) for i in tests if tasks[i][1]==lab)
            for lab in sorted({tasks[i][1] for i in tests})}))
    table(out/'ablation.csv',rows)
    info=dict(replayed=len(trace),fingerprints=len(fingerprints),epoch_witnesses=successes,
          triangle_patterns=len(raw),raw_programs=len(H),per_operator=len(PRE)*len(WIRES),
          all_checks='pass')
    write(out/'audit.json',info)
    print(info)
if __name__=='__main__': main(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'results')
