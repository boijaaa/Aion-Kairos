"""Exact satisfiability for equations x_u XOR x_v = twist over GF(2).
A conflict witness is a closed walk with XOR parity 1, not a general semantic proof.
"""
from collections import deque
from dataclasses import asdict

def solve(nodes, edges):
    graph={n.id:[] for n in nodes}
    for e in sorted(edges,key=lambda x:x.id):
        if e.left not in graph or e.right not in graph: raise ValueError('unknown endpoint')
        graph[e.left].append((e.right,e)); graph[e.right].append((e.left,e))
    assignment={}; parent={}; parent_edge={}; depth={}
    def witness(u,v,edge):
        a,b=u,v; left=[]; right=[]
        while depth[a]>depth[b]: left.append((a,parent[a],parent_edge[a]));a=parent[a]
        while depth[b]>depth[a]: right.append((parent[b],b,parent_edge[b]));b=parent[b]
        while a!=b:
            left.append((a,parent[a],parent_edge[a]));a=parent[a]
            right.append((parent[b],b,parent_edge[b]));b=parent[b]
        walk=left+list(reversed(right))+[(v,u,edge)]
        return {'closed_walk':[{'from':s,'to':t,'edge_id':e.id,'twist':e.twist,'origin':e.origin,'relation':e.relation,'evidence_ids':list(e.evidence_ids),'explanation':e.explanation} for s,t,e in walk], 'xor_parity':sum(e.twist for _,_,e in walk)%2}
    for start in sorted(graph):
        if start in assignment: continue
        assignment[start]=0; depth[start]=0; parent[start]=None; q=deque([start])
        while q:
            u=q.popleft()
            for v,e in graph[u]:
                required=assignment[u]^int(e.twist)
                if v not in assignment:
                    assignment[v]=required;parent[v]=u;parent_edge[v]=e;depth[v]=depth[u]+1;q.append(v)
                elif assignment[v]!=required:
                    w=witness(u,v,e)
                    assert w['xor_parity']==1
                    return {'consistent':False,'assignment':None,'witness':w}
    return {'consistent':True,'assignment':dict(sorted(assignment.items())),'witness':None}

def validate_certificate(nodes,edges,result):
    """Independent local check of returned satisfying assignment or odd closed walk."""
    ns={n.id for n in nodes}; es={e.id:e for e in edges}
    if result['consistent']:
        a=result['assignment']
        return set(a)==ns and all(type(v) is int and v in (0,1) for v in a.values()) and all((a[e.left]^a[e.right])==int(e.twist) for e in edges)
    w=result['witness']['closed_walk']
    if not w or result['witness']['xor_parity']!=1: return False
    parity=0
    for i,step in enumerate(w):
        e=es.get(step['edge_id'])
        if not e or {step['from'],step['to']}!={e.left,e.right} or step['to']!=w[(i+1)%len(w)]['from'] or step['twist']!=e.twist: return False
        parity^=int(e.twist)
    return parity==1
