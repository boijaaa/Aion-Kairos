"""Do not run until weights and learned tables have been frozen."""
from external import distance,terms
from external.solver import runner
from laboratory import *
from experiment import write,check
import csv,sys

def smt_gate(f,signals):
    conditions=[]
    for j in range(8):
        if (f>>j)&1:
            conditions.append('(and '+' '.join(q if j&(4>>i) else '(not '+q+')' for i,q in enumerate(signals))+')')
    return '(or '+' '.join(conditions)+')' if conditions else 'false'

def main(out):
    solve=runner()
    dest=out/'external'
    dest.mkdir(exist_ok=True)
    d=distance.certify(solve,dest)
    tri=json.loads((out/'full/triangle.json').read_text())
    programs=[tuple(map(int,r['contents'].split('/'))) for r in csv.DictReader((out/'evolution.csv').open())]
    win={int(i):w for i,w in tri['accepted'].items()}
    proved={};tt={}
    atoms=terms.atoms(list(range(8)))
    s=terms.preamble('any')
    def query(name,claim,expected):
        text=s+'(assert '+claim+')\n(check-sat)\n'
        (dest/(name+'.smt2')).write_bytes(text.encode('ascii'))
        status=solve(text)
        check(status==expected)
        return status
    for key in sorted({i for l in programs for i in l}&set(win)):
        op,idx,a,b=win[key]
        formula=terms.smt_expr(H[idx][1],atoms)
        vals=[atoms[a],atoms[b],formula]
        text=smt_gate(op,vals)
        status=query('transfer_'+str(op),'(distinct goal '+text+')','unsat')
        proved[op]=dict(expression=H[idx][1],wires=[a,b],counterexample=status)
        tt[op]=transform(H[idx][0],X[a],X[b],op)
    check(all(set(l)&set(proved) for l in programs))
    a,b=sorted(proved)
    check(win[a][1:]==win[b][1:])
    overlapping='(or '+' '.join('(and '+p+' '+q+')' for p,q in combinations(vals,2))+')'
    query('overlap',overlapping,'unsat')
    query('mutant','(distinct goal '+smt_gate(a^1,vals)+')','sat')
    # Count disagreement on unrestricted Boolean inputs only.
    info=dict(distance=d['checks'],transfer=proved,forbidden_overlap='unsat',invalid_gate='sat',
              unconstrained_difference=(tt[a]^tt[b]).bit_count(),trials=len(programs))
    write(dest/'summary.json',info)
    print(info)
if __name__=='__main__':main(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'results')
