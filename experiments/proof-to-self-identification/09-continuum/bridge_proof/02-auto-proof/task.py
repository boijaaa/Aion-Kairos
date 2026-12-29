"""Task adapter. BFS constructs finite examples directly from allowed bit flips.
SMT equivalence uses a separate, Bellman-certified distance generator.
"""
import ast
from collections import deque
from functools import lru_cache
from itertools import product
import distance

def kinds(word):
    for i,b in enumerate(word):
        if word.count(b)==1: return i+1
    return 0

@lru_cache(None)
def arcs(mask):
    edges=set()
    for w in product((0,1),repeat=3):
        for i,r in enumerate('ABC'):
            if r in mask:
                v=list(w)
                v[i]^=1
                edges.add((kinds(w),kinds(v)))
    return sorted(edges)

@lru_cache(None)
def paths(n,k,mask):
    goal=(n-3*k,k,k,k)
    queue=deque([goal])
    dist={goal:0}
    while queue:
        h=queue.popleft()
        for i,j in arcs(mask):
            if h[i]:
                v=list(h)
                v[i]-=1
                v[j]+=1
                v=tuple(v)
                if v not in dist:
                    dist[v]=dist[h]+1
                    queue.append(v)
    return dist

def physical(h,k):
    return tuple(paths(sum(h),k,m)[h] for m in ('ABC','AB','AC','BC'))

def feature(h,k,j):
    v=sorted(h[1:])
    return tuple(b for d in [3*k-sum(v)]+[a-k for a in v] for b in (d>=j,d<=-j))

def apply(bits,order):
    return sum(bool(bits[r])<<i for i,r in enumerate(order) if r is not None)

def smt_expr(expr,atoms):
    def rec(node):
        if isinstance(node,ast.Name) and node.id in ['x'+str(i) for i in range(len(atoms))]:
            return atoms[int(node.id[1:])]
        if isinstance(node,ast.BinOp) and isinstance(node.op,(ast.BitAnd,ast.BitOr)):
            op='and' if isinstance(node.op,ast.BitAnd) else 'or'
            return f'({op} {rec(node.left)} {rec(node.right)})'
        raise ValueError(expr)
    return rec(ast.parse(expr,mode='eval').body)

def valid(mode,h,k):
    return {'any':True, 'longest': k==sum(h)//3,'low':3*k<=sum(h[1:]),
            'mixed':3*k<=sum(h[1:]) and min(h[1:])<=k}[mode]

@lru_cache(None)
def catalogue(mode,nmax):
    # no answers computed here. Retain one example per raw vector.
    pool={}
    for n in range(3,nmax+1):
        for u in range(n+1):
            s=n-u
            for x in range(s//3+1):
                for m in range(x,(s-x)//2+1):
                    h=(u,x,m,s-x-m)
                    for k in range(1,n//3+1):
                        if not valid(mode,h,k): continue
                        for j in range(1,n+1):
                            pool.setdefault(feature(h,k,j),(h,k,j))
    return pool

@lru_cache(None)
def preamble(mode):
    scope={'any':'true','longest':'(= k (div n 3))','low':'(<= (* 3 k) s)',
           'mixed':'(and (<= (* 3 k) s) (<= x k))'}[mode]
    text='(set-logic QF_LIA)\n'+distance.definitions()+'\n'
    text+=''.join(f'(declare-const {v} Int)\n' for v in 'uabckj')
    text+="""(define-fun hi ((a Int)(b Int)) Int (ite (> a b) a b))
(define-fun lo ((a Int)(b Int)) Int (ite (< a b) a b))
(define-fun s () Int (+ a b c))
(define-fun n () Int (+ s u))
(define-fun x () Int (lo a (lo b c)))
(define-fun z () Int (hi a (hi b c)))
(define-fun m () Int (- s x z))
(assert (and (>= u 0) (>= a 0) (>= b 0) (>= c 0) (>= n 3)
  (>= k 1) (<= (* 3 k) n) (>= j 1)))
"""
    text+=f'(assert {scope})\n'
    for mask in ['ABC','AB','AC','BC']:
        text+=f'(define-fun d{mask} () Int (price{mask} u a b c (- n (* 3 k)) k k k))\n'
    text+='(define-fun goal () Bool (>= (- (lo dAB (lo dAC dBC)) dABC) j))\n'
    return text

def atoms(order):
    raw=[q for term in ['(- (* 3 k) s)','(- x k)','(- m k)','(- z k)']
         for q in [f'(>= {term} j)',f'(<= {term} (- j))']]
    return [raw[i] if i is not None else 'false' for i in order]

def instance(prefix,h,k,j):
    return prefix+''.join(f'(assert (= {key} {value}))\n'
                          for key,value in zip('uabckj',(*h,k,j),strict=True))

def solve_script(solve,folder,name,prefix):
    script=prefix+'(check-sat)\n'
    if folder is not None:
        (folder/(name+'.smt2')).write_bytes(script.encode('ascii'))
    result=solve(script)
    if result not in ('sat','unsat'): raise RuntimeError(result)
    return result

class Task:
    def __init__(self,mode,order,width,solve,folder):
        self.mode,self.order,self.width,self.solve,self.folder=mode,order,width,solve,folder
        self.pool={}
        for bits,example in catalogue(mode,width).items():
            self.pool.setdefault(apply(bits,order),example)
        self.calls=0
        self.scanned=0
    def more(self):
        if self.width>=12: return None
        self.width+=1
        for bits,example in catalogue(self.mode,self.width).items():
            self.pool.setdefault(apply(bits,self.order),example)
        return self.width,tuple(self.pool)
    def label(self,h,k,j):
        self.calls+=1
        d,*others=physical(h,k)
        c=min(others)
        return dict(h=h,k=k,j=j,code=apply(feature(h,k,j),self.order),
                    D=d,C=c,bit=int(c-d>=j))
    def ask(self,q): return self.label(*self.pool[q])
    def challenge(self,expr,column,t):
        # Counterexample selection happens only on SAT. The observation pool
        # can be narrower than the scope of this unbounded universal test.
        s=preamble(self.mode)
        s+=f'(assert (not (= goal {smt_expr(expr,atoms(self.order))})))\n'
        result=solve_script(self.solve,self.folder,'claim_'+str(t),s)
        if result=='unsat': return None
        for n in range(3,max(self.width+1,13)):
            for raw,triple in catalogue(self.mode,n).items():
                if sum(triple[0])!=n: continue
                self.scanned+=1
                row=self.label(*triple)
                if row['bit']!=((column>>row['code'])&1):
                    # Pin the counterexample and confirm the arithmetic query.
                    check=instance(s,*triple)
                    if solve_script(self.solve,self.folder,'witness_'+str(t),check)!='sat':
                        raise RuntimeError('BFS/SMT mismatch')
                    return row
        raise RuntimeError('No small witness for a SAT response. Increase the diagnostic range.')
