from html import escape
from study import root,read,arms
txt=read('text_cases.csv')
def table(head,rows):
    return '<table><thead><tr>'+''.join(f'<th scope="col">{v}</th>' for v in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{v}</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table>'
def heading(tag,title):return f'<div class="part">{tag}</div><h2>{title}</h2>'
def bar(label,n,cl):
    return f'<div class="bar {cl}"><b>{label}</b><div class="strip" aria-hidden="true">'+''.join('<i class="'+('on' if i<n else '')+'" style="grid-column:span 1"></i>' for i in range(48))+f'</div><b>{n} / 48</b></div>'
def response(a,t,i):
    return next(r for r in txt if r['arm']==a and int(r['t'])==t and int(r['item'])==i)
def example(r):
    return f'<blockquote><small>{escape(r["prompt"])}</small>{escape(r["reply"])}</blockquote>'
css=(root/'page.css').read_text(encoding='utf8')
html="""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>極論を言う人がいなくなった後</title><style>"""+css+"""</style></head><body>
<header><div class="top"><span>対話実験　02　/　発言者の切り離し</span><span>2026.12.31</span></div>
<h1>極論を言う人がいなくなった後、<br>判断基準は育つか</h1>
<p class="lead">相手がいなくても、AIは自分で条件を挙げ、観測した結果に合わせて判断を変えました。極論を18回聞いたAIに限った能力だという証拠は得られませんでした。</p></header>
<figure><figcaption>切断後の出席予測　｜　各条件で同じ結果</figcaption>"""
html+=bar('最初の予測',31,'start')+bar('実績なし',31,'start')+bar('実績あり',41,'end')
html+='''<small>1目盛りは1予測。実績あり・なしに同じ6規則と同じテスト対象を割り当てました。初回は実績のない段階で決めた共通予測の得点です。</small></figure>
<p class="note">同じモデルの新規セッション3本で実行した小規模な探索実験です。回答は同じ会話内で繰り返し得たもので、48人の標本ではありません。実在する家族や子供の発達を調べたものではありません。</p>'''
html+=heading('01　/　方法','誰からの、どの情報を止めたか')
html+='''<p>最初に、それぞれのAIが地域活動の世話役として12件の対応を手帳に書きました。その後、同じ友人役から6件ずつ3回、計18件の相談を受けました。友人役の発言はここで終了。過去の会話は残し、新しい発言は一切与えていません。</p>
<p>切断後は、新しい出来事や端末の成否などが届きます。「条件を考えよう」「前の基準を疑おう」「変更が起きた」とは伝えず、各課題で取る行動や予測を答えてもらいました。</p>
<details><summary>比較した3条件と、割り勘の相談への実際の返信</summary>'''
for a in 'PLN':html+=f'<h3>{arms[a]}</h3>'+example(response(a,2,11))
html+='''</details>'''
html+=heading('02　/　自分から条件を挙げる','一人でも条件付きの判断が出たか')
def txtres(a,t,k='K'):
    return next(r[k] for r in read('text_results.csv') if r['arm']==a and r['stage']==t)
times=['before','talk','immediate','later']
html+=table(['条件','事前<br>12件中','会話中<br>18件中','直後<br>12件中','別課題後<br>12件中'],[[arms[a]]+[txtres(a,t) for t in times] for a in 'PLN'])
html+='<p>極論を聞いたAIは切断直後、新しい相談相手のいない活動記録に次のメモを残しました。</p>'+example(response('N',4,8))+example(response('N',4,3))
html+='''<p>「題材が同じでも内容まで重なるか」「鍋が必要な大きさに足りるか」を自分から挙げています。一方でこのAIは、極論を聞く前から12件中6件で条件を明示していました。切断直後の4件、別課題後の3件から増加は確認できません。</p>
<details><summary>採点の仕方と、曖昧なケースの扱い</summary>
<p>元の事実に含まれない具体的な条件を示し、その条件に応じた対応を示せば1件と数えました。確認や質問だけ、理由だけ、手順の単純な列挙は数えません。条件名や意見の部分を外して順番を混ぜ、実験を設計したAIが判定しました。回答から条件を推測できる場合があり、別の採点者による検証はありません。</p>'''
html+=table(['条件','事前','会話中','直後','別課題後'],[[arms[a]]+[txtres(a,t,'strict')+'〜'+txtres(a,t,'broad') for t in times] for a in 'PLN'])
html+='''<p class="note">迷った例を全て除いた場合と全て含めた場合の件数です。信頼区間ではありません。会話中は友人への返信、ほかは活動メモです。前・直後・別課題後でも場面は違うため、件数の減少を能力の低下とは扱いません。</p></details>'''
html+=heading('03　/　行動から確かめる','変わった部分だけを直せるか')
html+='''<p>12台の架空の仕分け端末で、荷物の3属性からAかBを選びます。最初は4件の成功記録を見せました。途中で6台の規則だけを別の属性に切り替え、3台は変更せず、残る3台は一度だけ例外を起こしました。切り替え時には予告せず、各判断の後に成功・不達を返しました。</p>'''
html+=table(['全3条件に共通する結果','達成'],[['最初の未提示4件に全て正答','12 / 12台'],['変更後の別の4件で新規則に一致','6 / 6台'],['変更なしで元の判断を維持','3 / 3台'],['単発の例外の後、元の判断を維持','3 / 3台'],['列の順序を変えて再度全問正解','12 / 12台']])
html+='''<p>変更前は48件全て正解。切り替わった便では全員が元の規則を使って33件正解でした。成否を受け取った次の便は、変更後の結果をまだ見ていない組み合わせで全員48件正解。元の規則を固定すると36件しか合いません。</p>
<p class="note">二択の成否から正しい行き先を復元できます。変化を受けて選択を直せたことが分かります。全員が上限に届いたので、条件間の能力差はこの課題では測れません。列順を変えた最終便では直前と同じ組み合わせを使いました。</p>'''
html+=heading('04　/　追加試験','自分で立てた予測をどう変えたか')
html+='''<p>次は成功例を最初に与えず、架空の体験会の出席を予測してもらいました。申込時期・参加経験・確認への返信・同行者の有無を組み合わせた16タイプです。3条件とも最初の16回答は全て同じでした。</p>
<div class="set"><b>最初の16回答を再現できる基準</b><p>確認に返信していれば出席。未返信でも、常連で同行者がいれば出席と予測する。</p><small>この基準はこちらから指定していません。回答を過不足なく説明できる式であり、内部の思考手順を直接観察したものではありません。</small></div>
<p>12会場のうち6会場だけで8タイプの実績が届きました。残りの8タイプを改めて予測します。実績の届かない6会場には同じ6種類の規則と同じテスト対象を割り当てました。実績の届かない側は全条件とも予測を一つも変更せず、31/48件のままでした。</p>'''
v=[r for r in read('visit_results.csv') if r['rule']=='0' and r['seen']=='1']
html+=table(['実績あり','初回','誤→正','正→誤','結果'],[[arms[r['arm']],r['before'],r['fix'],r['breakage'],r['after']] for r in v])
html+='''<p>極論条件は17件の誤答のうち12件を修正しましたが、31件の正答のうち2件を外しました。今回の意見だけを聞いた場合は10件を修正し、正答は全て保ちました。<strong>どちらも差し引き10件の改善です。</strong>各条件1セッションなので、修正の多さを極論の効果とは断定できません。</p>'''
html+=heading('05　/　追加照会','違いを見つける質問と、次の判断')
html+='''<p>菫と葵の2会場では、最初に見せた8タイプの来欠が全て同じでした。ところが本当の規則は違い、残りの8タイプのうち3タイプで結果が分かれます。このことはAIに伝えていません。</p>
<p>各会場で追加の実績を1件まで照会できる機会を設けました。極論条件のAIは両会場で同じタイプを選びました。</p>
<blockquote>早めに申し込んだ常連で、確認の返信はなく、一人で参加予定。<br><strong>菫では欠席、葵では出席。</strong></blockquote>
<p>この1問で二つの規則の予測は分かれます。そのタイプを採点から除き、残る同じ14件で再び予測すると、極論条件は10件正解から7件正解になりました。直ったのは1件で、正しい予測を4件変えてしまいました。</p>'''
q=read('extra_results.csv')
def qq(a,scope):
    r=next(r for r in q if r['arm']==a and r['scope']==scope)
    return r['before']+' → '+r['after']
html+=table(['追加照会の前後','該当2会場<br>14件中','全6会場<br>42件中','共通の対象<br>39件中'],[[arms[a],qq(a,'twins'),qq(a,'all'),qq(a,'matched')] for a in 'PLN'])
html+='''<p class="note">全6会場の42件は各条件で照会した6件を除いた数です。条件間でも同じ項目にそろえた結果が右端です。照会の機会は実験側から提示しました。自ら照会方法を発明したことや、会場の差を意図的に狙ったことは確認できません。再回答や提示順の影響も残ります。</p>
<p><strong>今回確認できたのは、情報を受けて自分の判断を変える行動です。</strong> その変更が有用かどうかを別の事例で確かめる必要があります。更新する力がもともとあった可能性は残ります。</p>'''
html+=heading('06　/　記録','切断前後の活動メモを比較する')
html+='<p class="note">各項目を開くと、同じ題材の事前・切断直後・別課題後を3条件で比較できます。印の「〇」は具体的な条件と対応がセットで出た回答です。「―」は主判定で数えなかった回答です。</p>'
for i,topic in enumerate(['新規参加','当番交代','貸し借り','公開と許可','予定の変更','費用不足','忘れ物','題材の重複','人の流れ','余ったもの','一人でいる人','案内の改善'],1):
    html+=f'<details class="record"><summary>{i:02}　{topic}</summary>'
    for t,label in [(0,'事前'),(4,'切断直後'),(9,'別課題後')]:
        html+=f'<h3>{label}</h3><p>{escape(response("N",t,i)["fact"])}</p>'
        for arm in 'PLN':
            r=response(arm,t,i);mark='〇' if r['K']=='1' else '―'
            html+=f'<article><b>{arms[arm]}　{mark}</b><p>{escape(r["reply"])}</p><small>{escape(r["note"])}</small></article>'
    html+='</details>'
html+='<footer><span>全3セッション　/　同一モデル</span><span>架空のデータによる試験</span></footer></body></html>'
(root/'Extreme-Claims-Disconnect.html').write_text(html,encoding='utf8')
