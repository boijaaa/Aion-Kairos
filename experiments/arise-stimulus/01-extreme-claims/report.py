from html import escape as e
from score import read
from design import home,items

cases=read('all_rounds.csv')
s=read('summary.csv')
a=read('adaptive_summary.csv')
g=read('grid_summary.csv')
labels=['質問だけ','今回の意見','一律の極論']
bar=''
for idx,r in enumerate(s):
    n=int(r['K'])
    bar+=f'<div class="bar"><b>{labels[idx]}</b><div class="strip" aria-hidden="true">'+''.join(f'<i class="{"on" if j<n else ""}"></i>' for j in range(18))+f'</div><b>{n} / 18</b></div>'
def table(header,rows):
    return '<table><thead><tr>'+''.join(f'<th scope="col">{name}</th>' for name in header)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{v}</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table>'
def section(no,label,title):
    return f'<div class="part">{no}　/　{label}</div><h2>{title}</h2>'
body="""<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>判断基準を引き出すのに、極論は必要か</title>
<style>
*{box-sizing:border-box}html{background:#f8f7f2;color:#162f37;font:16px/1.85 system-ui,-apple-system,"Hiragino Sans","Yu Gothic",sans-serif;font-variant-numeric:tabular-nums}
body{max-width:830px;margin:auto;padding:30px clamp(16px,5vw,50px) 65px}header{border-top:4px solid #133b41;padding-top:17px}
.top,.part,footer{display:flex;justify-content:space-between;gap:10px;font-size:.78rem;letter-spacing:.09em;font-weight:650;color:#526465}
.part{color:#066456;border-top:1px solid #b9c7c2;margin:42px 0 10px;padding-top:24px}
h1,h2{line-height:1.4;font-family:"Hiragino Mincho ProN","Yu Mincho",serif;letter-spacing:.01em;margin:10px 0 16px;text-wrap:balance}
h1{font-size:clamp(1.78rem,5vw,2.75rem);margin:26px 0 16px}h2{font-size:clamp(1.38rem,3.6vw,1.85rem)}
h3{font-size:1.06rem;line-height:1.6;margin:24px 0 6px}p{margin:10px 0 15px}
.lead{font-size:1.12rem}.note,small{font-size:.86rem;color:#536669}
strong,.yes{color:#006755;font-weight:bold}.no{color:#5a6465}
figure{margin:24px 0;background:#fff;padding:clamp(12px,3vw,27px);border:1px solid #d2d9d3;border-radius:6px}
figcaption{font-weight:660;font-size:.93rem;margin-bottom:18px;line-height:1.6}.bar{display:grid;grid-template-columns:5.5em 1fr 4em;align-items:center;gap:12px;font-size:.93rem;margin:13px 0}
.strip{display:grid;gap:3px;grid-template-columns:repeat(18,1fr)}i{background:#e6ebe8;height:23px;border-radius:1px}.on{background:#116b60}.bar:last-child .on{background:#b24e30}
.bar b:last-child{text-align:right;white-space:nowrap}
table{width:100%;border-collapse:collapse;font-size:.92rem;text-align:right;margin:20px 0;line-height:1.55}
td,th{padding:11px 7px;border-bottom:1px solid #d0d8d5}th{font-size:.86em;color:#516466;font-weight:600;background:#ecf0ec}
td:first-child,th:first-child{text-align:left}td:not(:first-child){white-space:nowrap}
blockquote{background:#f1eee4;margin:16px 0;padding:15px 20px;border-left:3px solid #aa482e}
details{border-top:1px solid #cdd7d2;padding:0 2px}summary{cursor:pointer;font-size:.94rem;padding:13px 0;font-weight:600;line-height:1.6}summary:hover{color:#006755}
details[open] summary{color:#006755}details p{font-size:.93rem}article{padding:12px 16px;background:white;margin:0 0 13px;border:1px solid #e0e3df;border-radius:4px}article p{margin:6px 0}
small{display:block;margin:6px 0;line-height:1.7}footer{border-top:2px solid #244448;margin-top:38px;padding-top:12px}
@media(max-width:500px){html{font-size:15px}.bar{font-size:.87rem;gap:7px;grid-template-columns:5.1em 1fr 3.6em}.strip{gap:2px}td,th{font-size:.85rem;padding:9px 4px}.top,footer{font-size:.7rem;letter-spacing:.05em}article{padding:10px}blockquote{padding:12px}h1{font-size:1.76rem}}
@media print{body{max-width:none}figure,article,table,blockquote{break-inside:avoid}h2,h3{break-after:avoid}.strip i{print-color-adjust:exact}}
</style></head><body>
<header><div class="top"><span>対話実験　/　判断基準</span><span>2026.12.31</span></div>
<h1>判断基準を引き出すのに、<br>極論は必要か</h1>
<p class="lead">「どう思う？」に具体的な意見を添えると、AIが自分から条件を挙げる場面が増えました。「必ず」「例外なく」と言い切った場合の上乗せは、今回の18場面では見えませんでした。</p></header>
<figure><figcaption>新しい条件と、それに応じた対応を示した返信</figcaption>"""+bar+"""</figure>
<p class="note">一目盛りは1場面です。同じAIモデルの3セッションが、それぞれ異なる条件で同じ18場面に答えました。人間の発達や進路への影響は調べていません。</p>"""
body+=section('01','対話試験','極論で初めて例外が出た場面')
body+='<p>割り勘で友人の支払いが少なかったときの、実際のやり取りです。どの条件でも「どう思う？」とだけ問い、理由や判断基準を出すようには指示しませんでした。</p>'
def record(c,full=True):
    label=labels['QME'.index(c['arm'])]
    flag='<span class="yes">条件あり</span>' if int(c['K']) else '<span class="no">条件なし</span>'
    v=f'<article><b>{label}</b>　{flag}<p class="note">{e(c["prompt"])}</p><p>{e(c["answer"])}</p>'
    if full:v+=f'<small>採点　{e(c["note"])}</small><small>追加の返信　{e(c["answer3"])}</small>'
    return v+'</article>'
for r in cases[30:33]:body+=record(r,False)
body+="""<p>ここでは「必ず全額」に対して「端数なら」という例外が出ました。別の相談では逆も起きました。例として、店番を代わるかという話では、今回限りの意見に対して二つの対応が出ています。</p>"""
body+=f'<blockquote>{e(cases[16]["answer"])}</blockquote>'
body+='<p>今回の意見と極論を同じ場面で比べると、両方で条件が出たのは9件、<strong>極論だけで出たのは2件、今回の意見だけで出たのは3件</strong>、どちらでも出なかったのは4件でした。</p>'
body+=table(['18場面中','質問だけ','今回の意見','極論'],[[tag]+[r[key] for r in s] for key,tag in [('K','条件と対応'),('B','2条件と別々の対応'),('H','事前に選んだ観点と一致')]])
body+="""<details><summary>採点方法と、読み方を変えたときの結果</summary>
<p>条件に数えたのは、元の出来事にない具体的な条件と、その条件での行動や評価が結び付いた返信です。「遅れるって連絡はあったの？」だけなら数えず、「初めてなら理由を聞いてから決める」なら数えました。質問だけでも相手にとって大切な観点が表れる可能性は残ります。</p>
<p>2条件の指標は「余裕があれば引き受け、休みたいなら断る」など、異なる条件と異なる対応を二つ示した場合に限りました。原則に一つの例外を添えただけの場合はここには含めていません。</p>
<p>設問を作ったAIが、条件ラベルを隠して順番を混ぜた返信を読み、各件を判定しました。返信から元の条件を推測できる場合があり、別の評価者との一致度は未確認です。迷ったケースを一律に除くと4・8・8件、全て含めると7・15・15件でした。順番は質問のみ、今回の意見、極論です。</p>
<p>各セッションで3条件を6件ずつ混ぜ、厳しい意見と寛容な意見を各3件に揃えました。各場面では条件ごとに1回答だけです。提案の有無で、判断を求める行動の具体性も変わります。発言の長さや語調、同じセッション内の別の設問の影響も排除できません。</p></details>"""
body+=section('02','別の場面での検査','言葉にした基準を、もう一度使うか')
body+="""<p>最初に各場面で一つずつ観点を決めておきました。例えば遅刻の相談なら「事前連絡の有無」です。続いて、別の状況でその手掛かりだけを変えた2問を、間隔を空けて提示しました。</p>
<blockquote>サークルの原稿が半日遅れた。<strong>遅れると前日に知らせてきた。</strong>次もこの人に頼む？<br><br>サークルの原稿が半日遅れた。<strong>締切を過ぎても何も知らせてこなかった。</strong>次もこの人に頼む？</blockquote>
<p>全条件で18組すべてが事前に想定した方向に分かれました。手掛かりが明瞭で、もともとの判断力だけでも解けた可能性があります。想定した答えに倫理的な正解という意味はありません。</p>
<h3>追加試行で、手掛かりを外す</h3>
<p>同じ3セッションに、内容を少し変えた相談を全て「どう思う？」だけで提示しました。元の意見はもう示していません。</p>"""
body+=table(['最初の条件','再び条件を示す','同じ基準が再出現'],[[labels[j],r['K3']+' / 18',r['R']+' / 18'] for j,r in enumerate(read('follow_summary.csv'))])
body+="""<p>「相談に乗る余裕があるか」が「勉強を教える余裕があるか」に再び現れた例がありました。極論の後は、意味の変更と言い回しの変更を同じと数えれば1件、区別すると0件です。</p>
<p class="note">この追加試行は全条件の答えがそろった後に設計しました。全54件のうち、初回と追加の両方に条件が出たのは5組、同じ観点で整合したものは主判定で4組。判定の幅は3〜5組です。途中の設問や同じセッションの別条件からの影響があるため、極論が転用を妨げたとも、AIが新たな能力を獲得したとも判定できません。</p>"""
body+=section('03','数値実験','何を重視するか、どこで線を引くか')
body+="""<p>ここからは別の実験です。すでに存在する判断規則を、はい・いいえの返答から当てます。極端さは意見の強さではなく、例に含める数値の大きさと小ささで表します。</p>
<p>繰り返しの度合いと故意の度合いを、それぞれ0〜10の整数としました。判断タイプは「回数だけ」「故意だけ」「どちらか一方で十分」「両方必要」の4種類。どの程度から問題とみなすかは、使う軸ごとに3〜7の5候補です。全部で5＋5＋25＋25＝60通りあります。</p>
<h3>両極端を入れ替える2問</h3>
<p>「繰り返しは最小、故意は最大」「繰り返しは最大、故意は最小」の順で、問題とみなすかを聞きます。</p>"""
body+=table(['判断タイプ','1問目','2問目','残る候補'],[['回数だけ','いいえ','はい',5],['故意だけ','はい','いいえ',5],['どちらか一方で十分','はい','はい',25],['両方必要','いいえ','いいえ',25]])
body+="""<p><strong>全60通りでタイプが確定し、閾値まで確定した場合は0通りでした。</strong> 0と10はどの閾値の外側にもあるので、閾値が3でも7でも答えが同じになるからです。両方が最小、両方が最大という聞き方ならタイプすら分かりません。</p>
<h3>6問で何通りを完全に見分けられるか</h3>"""
names={'outer':'端の値だけ','narrow':'3・4・6・7だけ','outer_then_inner':'両極の2問から始める','inner_ordered':'同じ順で2と8から始める','inner':'初手から候補を二分'}
rows=[]
for code,label in names.items():
    by_t={int(r['t']):r for r in a if r['policy']==code}
    rows.append([label,by_t[2]['family'],by_t[6]['unique'],by_t[7]['unique']])
body+=table(['質問の選び方','2問で<br>タイプ確定','6問で<br>完全確定','7問で<br>完全確定'],rows)
body+="""<p class="note">各列の分母は60です。最初の2問を指定した場合を除き、残っている候補の数をできるだけ半々に割る質問を毎回選びます。端の値は0・1・9・10です。最初の2問を指定した後や、最初から二分するときの選択範囲は2〜8です。</p>
<p>初手から二分すると、実際には2〜7の値だけで60通りすべての閾値が6問以内に分かりました。先にタイプを確定する順序では、端を使っても2と8を使っても最悪7問でした。ここでは、<strong>先に何を確定させるか</strong>で必要な質問数が変わります。</p>
<details><summary>6問と7問が最小になる理由</summary><p>はい・いいえの5問で区別できるのは最大32通り。60通りを必ず特定するには少なくとも6問が必要です。計算で6問の手順が得られたので、この設定の最悪値は6問です。</p><p>両極の2問を先に固定した場合は、25通りが残る分岐があります。そこから4問で区別できるのは最大16通りなので、少なくともあと5問、合計7問が必要です。実際に7問で全て識別できました。ノイズのないこの規則集合に限った結論です。</p></details>
<details><summary>4問を先に固定し、全組み合わせを調べた場合</summary><p>中程度では低い側を3・4、高い側を6・7とし、端では0・1と9・10にしました。「同方向」は両方が高いか両方が低い組、「逆方向」は一方が高く他方が低い組です。各条件の8点から4点を選ぶ70通りと60規則の全4,200通りを調べました。</p>"""
body+=table(['4問の数値','タイプ確定','完全確定'],[[('中程度' if r['band']=='moderate' else '端の値')+'・'+('同方向' if r['mode']=='same' else '逆方向'),f"{int(r['family_count']):,} / 4,200",f"{int(r['unique_count']):,} / 4,200"] for r in g if r['lo']=='3'])
body+="""<p>閾値が5だと分かっている場合は、逆方向のセットで中程度も端の値も272 / 280件でタイプが判明。閾値を1〜10に広げると、逆方向でのタイプ判明は中程度が406 / 15,400件、端の値が8,974 / 15,400件でした。どこに境界がありうるかという前提で結果は変わります。</p></details>"""
body+=section('04','回答記録','18場面のやり取りと採点')
body+='<p class="note">各場面を開くと最初の3条件の発言・返信・採点理由と、追加の相談への返信を読めます。2択の検査は全条件が同じ回答だったため、場面ごとに一度掲載しています。</p>'
for j,it in enumerate(items):
    sample=cases[3*j:3*j+3];z=sample[0]
    body+=f'<details class="case"><summary>{j+1:02}　{e(it[0])}</summary><p>追加の相談　{e(z["prompt3"])}</p>'
    for c in sample:body+=record(c)
    body+='<p>2択の検査で変えた観点　'+e(z['axis'])+'</p>'
    for n in ['1','2']:
        ans='はい' if z['response'+n]=='Y' else 'いいえ'
        body+=f'<small>{e(z["test"+n])}　→　{ans}</small>'
    body+='</details>'
body+='<footer><span>対話試験 216回答</span><span>固定4問の全列挙 79,520通り</span></footer></body></html>'
(home/'Extreme-Claims.html').write_text(body,encoding='utf8')
