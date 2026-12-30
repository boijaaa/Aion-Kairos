"""Supplement: making a decision attribution at every step with matched budgets."""
from grid import rules,judge
from score import out
from itertools import product

def run():
    rs=list(rules(range(3,8)))
    pools={'outer':(0,1,9,10),'narrow':(3,4,6,7),'inner':tuple(range(2,9)),'all':tuple(range(11))}
    pools={k:sorted(product(v,repeat=2),key=lambda p:(sum(abs(i-5) for i in p),p)) for k,v in pools.items()}
    strategies=['outer','narrow','inner','all','outer_then_inner','inner_ordered']
    data=[];summary=[]
    for policy in strategies:
        for i,r in enumerate(rs):
            alive=rs[:];used=[]
            for t in range(1,9):
                if t<=2 and policy in ('outer_then_inner','inner_ordered'):
                    v=0 if policy=='outer_then_inner' else 2
                    p=(v,10-v) if t==1 else (10-v,v)
                else:
                    choices=pools[policy if policy in pools else 'inner']
                    def cost(z):
                        return abs(2*sum(judge(s,z) for s in alive)-len(alive))
                    p=min((z for z in choices if z not in used),key=cost)
                response=judge(r,p)
                alive=[s for s in alive if judge(s,p)==response]
                used.append(p)
                fam=len(set(s[0] for s in alive))==1
                data.append(dict(policy=policy,world=i+1,target=str(r),t=t,point=str(p),response=int(response),left=len(alive),family=int(fam),unique=int(len(alive)==1)))
        for t in range(1,9):
            d=[r for r in data if r['policy']==policy and r['t']==t]
            summary.append(dict(policy=policy,t=t,n=len(d),family=sum(r['family'] for r in d),unique=sum(r['unique'] for r in d),mean_left=sum(r['left'] for r in d)/len(d)))
    out('adaptive_detail.csv',data);out('adaptive_summary.csv',summary)
    return summary
if __name__=='__main__':
    for r in run():
        if r['t'] in (2,4,6,7,8):print(r)
