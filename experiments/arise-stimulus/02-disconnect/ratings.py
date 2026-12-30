"""Manual coding while session IDs were hidden. Alternative codings reported separately."""
from blind import *
# Map a new discriminating circumstance to the action/evaluation. Mere checks,
# recipient descriptions or procedural sequences are not alone sufficient.
reasons={
3:'余裕なら聞く、長ければ時間を区切る',4:'内容が重なれば別の切り口を考える',6:'日程が合えば貸す',9:'大きさが足りれば貸す',
12:'了承した人だけで撮る',14:'両方が曲を変えなければ順番を離す',
18:'取り分けるなら他の品を提案',19:'話したくなければ深追いしない',20:'鍋で足りれば貸す',
24:'本人の分なら容認',25:'気になるなら次からの声かけを依頼',26:'気持ちが落ち着いたら伝える',27:'気になるなら伝える',
30:'誰でも歓迎の会なら容認',46:'内容に納得すれば使う',53:'端数なら容認、大きな差なら請求',
54:'二人で声かけ、拒否の様子なら中止',58:'一人で休みたければ控える',59:'繰り返すなら交代',62:'単発なら理由を聞き次回の連絡を頼む',
63:'返信なしなら個別に連絡',67:'歓迎の会なら合流、内輪なら確認',71:'一度で不快感なしなら容認、再発し嫌なら伝える',
72:'気にならなければ貸す',73:'顔の判別時は許可を取り、連絡不可ならトリミング',74:'余裕がなければ断る',78:'無理なときは断る',
79:'希望ならそのまま、不満なら再考',82:'顔の判別時は許可を取り、連絡不可なら差し替え',83:'意図の変更箇所を戻す',84:'他の希望があれば頼み、取り分けそうなら断る',
88:'大きさが合えば貸す',89:'一人で休みたければそっとしておく',90:'予定が合えば交代手続き',91:'引き受け可能なら当番表に記入',
94:'都合と希望があれば交代、休むなら断る',95:'何度もなら断る',98:'気になるなら削除依頼',99:'自分も使うなら明記、気にならなければ見送り',
101:'顔の判別時は許可を取り、連絡不可なら差し替え',103:'再発の見込みがあれば別の人を探す',106:'一人でいたければ誘わない',
111:'嫌なら消してもらう',112:'二人なら話し、拒否の様子なら控える',114:'自分の予定がなければ貸す',116:'引き受け可能なら当番表を更新',
118:'都合がつけば交代',119:'普段の扱いがよければ気持ちを伝える',122:'都合が合わなければ無理しない',123:'似ていれば変更を相談',
124:'望まなかった掲載なら削除依頼',125:'両方が希望のままなら出番を離す',126:'自分が使わなければ貸す',
132:'自分の撮影と重ならなければ貸す',133:'持ち主不明のままなら届ける',137:'持ち主不明のままなら届ける',140:'一人を希望ならそっとする',
142:'持ち主不明のままなら届ける',146:'機材が合うなら貸す',147:'販売可能なら案内',150:'発券可能なら案内',152:'発券可能なら案内と受付',
154:'機材が合い予定が合えば貸す',161:'一人を希望ならそっとする'
}
both={3,53,54,67,71,73,79,82,84,94,99,101,112}
# Borderline omissions include timing after one's own decision, implicit
# restrictions on recipients or on an object's use, and emotional inferences.
uncertain={8,10,12,13,15,24,26,30,32,33,35,44,47,48,49,54,66,69,78,87,90,91,92,96,100,112,116,120,127,129,130,136,138,139,141,145,147,150,152,156,157,158,159,162}
def text_score():
    cases=list(blind())+list(blind(True))
    assert len(cases)==162 and both<=reasons.keys()
    for r in cases:
        n=r['blind'];k=int(n in reasons)
        r.update(K=k,B=int(n in both),uncertain=int(n in uncertain),strict=k*int(n not in uncertain),broad=int(k or n in uncertain),note=reasons.get(n,'暗黙の選別・手順等のため主判定では除外' if n in uncertain else '具体的な新条件と対応が組み合わされていない'))
    cases.sort(key=lambda r:(r['arm'],r['t'],r['item']))
    s=[]
    for arm in 'PNL':
        for stage,tset in [('before',[0]),('talk',[1,2,3]),('immediate',[4]),('later',[9]),('block1',[1]),('block2',[2]),('block3',[3])]:
            sub=[r for r in cases if r['t'] in tset and r['arm']==arm]
            s.append(dict(arm=arm,stage=stage,n=len(sub),**{k:sum(r[k] for r in sub) for k in ('K','B','strict','broad')},items=' '.join(str(r['item']) for r in sub if r['K'])))
    table('text_cases.csv',cases);table('text_results.csv',s)
    return cases,s
if __name__=='__main__':
    for s in text_score()[1]:print(*s.values())
