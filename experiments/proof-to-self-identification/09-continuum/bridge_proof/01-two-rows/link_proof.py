"""Turn the actual search artifacts into SMT queries. No training width bound.
This checks exact coverage of the projected input domain, all retained
truth tables, and the extra result about appending a common column.
"""
import argparse,ast,csv,json
from pathlib import Path
from symbolic import PREAMBLE,runner,HERE

def verify(q,text):
    if not q: raise AssertionError(text)

def compile_expr(expr,atoms):
    # Accept only the grammar actually emitted by the upstream enumerator.
    def visit(node):
        if isinstance(node,ast.Name) and node.id in ['x'+str(i) for i in range(8)]:
            return atoms[int(node.id[1])]
        if isinstance(node,ast.BinOp) and isinstance(node.op,(ast.BitAnd,ast.BitOr)):
            op='and' if isinstance(node.op,ast.BitAnd) else 'or'
            return f'({op} {visit(node.left)} {visit(node.right)})'
        raise ValueError(expr)
    return visit(ast.parse(expr,mode='eval').body)

def certificate(results):
    search=json.loads((results/'search.json').read_text(encoding='utf8'))
    d,alpha,beta,bias=search['side']['selected']
    learned=f'(hi 1 (lo (div (+ (* {alpha} u) (* {beta} s) {bias}) {d}) (div n 3)))'
    yield '07_selected_side',f'(= ks {learned})'
    for i,(name,job,k) in enumerate((('all','all5','k'),('opt','opt4','ks'))):
        rec=search[job]
        verify(len(rec['models'])==rec['audited_left']>0,job)
        with (results/(name+'_patterns.csv')).open(encoding='utf8') as f:
            bank={int(r['code']):int(r['label']) for r in csv.DictReader(f)}
        features=[]
        for v in (f'(- (* 3 {k}) s)',f'(- x {k})',f'(- m {k})',f'(- z {k})'):
            features.extend([f'(>= {v} j)',f'(<= {v} (- j))'])
        code='(+ '+' '.join(f'(ite {term} {1<<bit} 0)' for bit,term in enumerate(features))+')'
        disj='(or '+' '.join(f'(= code {r})' for r in sorted(bank))+')'
        yield f'{8+2*i:02}_{name}_coverage',f'(let ((code {code})) {disj})'
        target=f'(>= (- (C {k}) (D {k})) j)'
        tests=[]
        for item in rec['models']:
            col=int(item['column'],16)
            verify(all(((col>>q)&1)==b for q,b in bank.items()),item)
            result=compile_expr(item['expression'],features)
            tests.append(f'(= target {result})')
        yield f'{9+2*i:02}_{name}_functions',f'(let ((target {target})) (and\n  '+'\n  '.join(tests)+'))'
    # Only n and the feasible upper bound change on appending an equal column.
    # D(i) and C(i) depend on i,a,b,c, not u. Apply the minimizer theorem to n+1.
    gain='(- (C ks) (C (hi 1 (lo (div (+ s 1) 3) (div (+ n 1) 3)))))'
    yield '12_common_column',f'''(let ((gain {gain}))
      (and (<= 0 gain) (<= gain 2)
           (= (= gain 2) (and (= u 0) (= r 2) (<= m (- t 2))))))'''

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--results',type=Path,default=HERE/'results')
    p.add_argument('--out',type=Path,default=HERE/'smt')
    p.add_argument('--emit-only',action='store_true')
    args=p.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    solve=None if args.emit_only else runner()
    lines=[]
    for name,claim in certificate(args.results):
        source=PREAMBLE+f'; Expected: unsat\n(assert (not {claim}))\n(check-sat)\n'
        (args.out/(name+'.smt2')).write_bytes(source.encode('ascii'))
        if solve:
            result=solve(source)
            print(name,result,flush=True)
            verify(result=='unsat',name)
            lines.append(name+'  '+result)
    if lines:
        (args.out/'linked_checks.txt').write_bytes(('\n'.join(lines)+'\n').encode('ascii'))

if __name__=='__main__': main()
