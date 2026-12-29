"""External checker only. Not imported by either learner."""
import ast
from functools import lru_cache
from . import distance
def smt_expr(expr,atoms):
    def rec(node):
        if isinstance(node,ast.Name) and node.id in ['x'+str(i) for i in range(len(atoms))]:
            return atoms[int(node.id[1:])]
        if isinstance(node,ast.BinOp) and isinstance(node.op,(ast.BitAnd,ast.BitOr)):
            op='and' if isinstance(node.op,ast.BitAnd) else 'or'
            return f'({op} {rec(node.left)} {rec(node.right)})'
        raise ValueError(expr)
    return rec(ast.parse(expr,mode='eval').body)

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

