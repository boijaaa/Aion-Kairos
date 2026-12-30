# Extracted from Extreme-Claims-Disconnect, cut/visit.py.
import itertools
features=list(itertools.product((0,1),repeat=4))
def name(p):
    return ''.join(pair[x] for pair,x in zip(['直早','初常','未済','単同'],p))
def visit(i,p):
    e,r,c,g=p
    return '来' if [
        c and r, e or g, c+r+g>=2,
        r or (c and e), (g or c) and e, (e and r) or (g and c)
    ][i] else '欠'
