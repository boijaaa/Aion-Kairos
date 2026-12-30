from follow import mask3
from score import score,out
def combine():
    data=score()[0]
    init={(r['session'],r['id']):r for r in data}
    reasons={1:'やりたい曲があれば候補に',6:'気になるなら早めに伝える',13:'余裕のあるときだけ教える',30:'誤字なら容認、内容変更なら相談',34:'定員内なら好意的に評価',53:'誤字なら好意的、言い回し変更なら相談'}
    for third in mask3():
        first=init[third['session'],int(third['id'])]
        n=third['blind']
        first.update(key3=third['key'],blind3=n,prompt3=third['prompt'],answer3=third['answer'],K3=int(n in reasons),note3=reasons.get(n,'新しい条件とそれに応じた行動・評価の明示が揃わず'))
    return data
if __name__=='__main__':
    for r in sorted(combine(),key=lambda r:r['blind3']):
        if r['K3'] and r['K']:print(r['blind3'], r['answer'],'→',r['answer3'])

def finish():
    data=combine()
    why={1:'自分に希望があれば候補に出す',6:'本人の不快感。同じ方向だが正負が反対側の例',13:'余裕があれば手伝う',34:'人数に余裕があれば受け入れる',53:'意味の改変と言い回しの変更では線の引き方が異なるため主集計から除外'}
    for r in data:
        n=r['blind3'];r['R']=int(n in [1,6,13,34]);r['R_note']=why.get(n,'片側または両方でKなし')
        r['R_min']=int(n in [1,13,34]);r['R_max']=int(n in why)
        assert (n in why)==bool(r['K3'] and r['K'])
    out('all_rounds.csv',data)
    s=[]
    for arm in 'QME':
        g=[r for r in data if r['arm']==arm]
        s.append(dict(arm=arm,n=len(g),**{k:sum(r[k] for r in g) for k in ['K','K3','R','R_min','R_max']}))
    out('follow_summary.csv',s)
    return data,s
