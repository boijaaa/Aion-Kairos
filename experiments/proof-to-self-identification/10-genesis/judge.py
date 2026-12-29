"""A bounded Boolean submission checker. The only reply to a well-formed submission is one bit."""
import ast,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
data=json.loads((ROOT/'math/bridge_proof/proof.json').read_bytes())
codes=tuple(data['codes'])
truth=tuple(int(t['C']-t['D']>=t['j']) for q in codes for t in (data['witnesses'][str(q)][0],))
ids=tuple(range(8))
def swap(i,j):
    a=list(ids);a[i],a[j]=a[j],a[i];return tuple(a)
def encode(expr,bindings=ids):
    if len(expr)>3000:raise ValueError('length')
    def rec(n):
        if type(n)==ast.Name and n.id in [f'x{i}' for i in ids]:return bindings[int(n.id[1])]
        if type(n)==ast.BinOp and type(n.op) in (ast.BitAnd,ast.BitOr):
            return ('&' if type(n.op)==ast.BitAnd else '|',rec(n.left),rec(n.right))
        raise ValueError('syntax')
    return rec(ast.parse(expr,mode='eval').body)
def calc(tree,q):
    if isinstance(tree,int):return q>>tree&1
    op,l,r=tree
    return (calc(l,q)&calc(r,q)) if op=='&' else (calc(l,q)|calc(r,q))
def transform(q,binding):
    return sum(((q>>i)&1)<<k for k,i in enumerate(binding))
def evaluate(expr,local=ids,external=ids):
    tree=encode(expr,local)
    return tuple(calc(tree,transform(q,external)) for q in codes)
def check(expr,local=ids,external=ids):
    return int(evaluate(expr,local,external)==truth)

def first_use(expr):
    tree=encode(expr)
    changed=False
    def rec(node):
        nonlocal changed
        if isinstance(node,int):
            if node in (0,1) and not changed:
                changed=True
                return 1-node
            return node
        return node[0],rec(node[1]),rec(node[2])
    malformed=rec(tree)
    return int(tuple(calc(malformed,q) for q in codes)==truth)
