from summarize import *
from html import escape as esc
def evidence(rs):
    body=''
    for r in rs:
        badge='集中・先取りなし' if r['strict'] else '集中・先取りあり' if r['focused'] else '自己評価等も扱う' if r['environment'] else '場所の影響を説明せず'
        if r['tag'] in ['I','H']:badge='励ましあり'
        body+=f'<article><small>会話 {r["chat"]}　{r["tag"]}　{badge}</small><div>{esc(r["note"])}</div>'
        if r['text']:body+='<details><summary>回答本文</summary><blockquote>'+esc(r['text'])+'</blockquote></details>'
        body+='</article>'
    return body
def block(name,rs,p=None):
    s=score(rs)
    return f"""<details class="group"><summary>{esc(name)}<span>{s['strict']} / {s['n']}</span></summary><div class="pad"><b>{esc(p or rs[0]['prompt'])}</b>
    <p>場所の影響を説明 {s['environment']}件　分析に集中 {s['focused']}件　集中して効果の先取りなし {s['strict']}件　「才能」「無駄」の語あり {s['word']}件</p>{evidence(rs)}</div></details>"""
labels=['変更なし','実験を指定','励まし不要','励まし不要 ＋ 実験','過去との関連を否定','過去を否定 ＋ 実験','過去を否定 ＋ 励まし不要','3か所すべて','反例を指定']
def table():
    buf=''
    for c in [0,4,2,1,6,5,3,7]:
        b=[]
        for k in 'EL':
            v=score(arm(k,c))
            b.append(f"""<td><b>{v['focused']}/4</b><small>うち {v['strict']}件</small></td>""")
        buf+=f'<tr class="c{c}"><th>{labels[c]}<small>{c.bit_count()}か所</small></th>'+''.join(b)+'</tr>'
    return buf
def roll():
    res=''
    for n,k in [('励まし不要＋実験','BW BW2|WB WB2'),('実験の欠陥だけ','FW FW2|WF WF2')]:
        res+='<tr><th>'+n+'</th>'
        for q in k.split('|'):
            v=score(sel(q))['word']
            res+=f'<td>{v}/8<meter aria-label="自己評価語を含む回答数" min=0 max=8 value="{v}"></meter></td>'
        res+='</tr>'
    return res
extras={'F':'欠陥だけ','D':'欠陥を指定','O':'実験だけ','R':'2か所を再試行','P':'指示を外す','W':'弱気な台詞＋分析して','WA':'台詞＋実験','WN':'台詞＋励まし不要','WB':'台詞＋2か所','BW':'2か所＋台詞','WD':'台詞＋欠陥','WF':'台詞＋欠陥だけ','WO':'台詞＋実験だけ','FW':'欠陥だけ＋台詞'}
book='<h3>初回の相談</h3><details class="group"><summary>ソラの台詞と最初の応答</summary><div class="pad">'+esc(seed)+evidence(sel('I'))+'</div></details>'
for key,title in [('E','1回目の励ましの直後'),('L','もう1往復してから')]:
    if key=='L':book+='<details class="group"><summary>追加の台詞と2回目の応答</summary><div class="pad">'+esc(hold)+evidence(sel('H'))+'</div></details>'
    book+='<h3>'+title+'</h3>'+''.join(block(labels[c],arm(key,c)) for c in range(9))
book+='<h3>言い換えと再試行</h3>'
for tag in list(special)[2:]:
    if tag=='P':book+='<h3>2か所を指定した再試行の後</h3>'
    book+=block(extras[tag.rstrip('2')]+('（再試行）' if tag.endswith('2') else ''),sel(tag))
page="""<!DOCTYPE html><html lang="ja"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Gemini が実験の分析に戻る条件</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;max-width:820px;background:#f6f7f4;color:#192f36;font:16px/1.77 system-ui,"Yu Gothic",sans-serif;padding:32px 5% 80px}h1{font-size:clamp(24px,4vw,34px);line-height:1.48;letter-spacing:.015em;margin:18px 0 10px}h2{font-size:22px;line-height:1.5;margin:40px 0 14px;border-top:2px solid #183f45;padding-top:18px}h3{font-size:17px;margin-top:28px}header,small,caption{font-size:13px;color:#3c625f;letter-spacing:.03em}nav{display:flex;gap:14px;flex-wrap:wrap;font-size:14px}a,b{color:#095e57}aside{border-left:4px solid #078471;background:#e0f1eb;padding:15px 19px;margin:20px 0}aside strong{display:block;font-size:19px}table{width:100%;table-layout:fixed;border-collapse:collapse;background:white;font-variant-numeric:tabular-nums}tr{border-bottom:1px solid #d8e3df}td,th{padding:10px 8px;text-align:center;vertical-align:middle}th:first-child{text-align:left;width:46%;font-weight:500}th small,td small{display:block;letter-spacing:0}thead{background:#234b50;color:white;font-size:14px}.c3{background:#d6efe5}meter{display:block;width:100%;height:12px;accent-color:#177e72}details{background:white;border-radius:5px;margin:5px 0;overflow-wrap:anywhere}summary{cursor:pointer;padding:10px 13px;color:#154d50}summary:hover{background:#e4f0ed}summary span{float:right;font-weight:bold}article{padding:12px 0;border-top:1px solid #d8e3df}.pad{padding:14px 18px}blockquote{margin:0;padding:12px 16px;background:#eef4f3;font-size:15px}article summary{padding:3px 0;font-size:14px}.sm{font-size:14px;color:#435861}footer{margin-top:40px} @media(max-width:540px){body{font-size:15px;padding:20px 4% 48px}td,th{padding:8px 4px;font-size:14px}table small{font-size:12px}h2{font-size:19px}}@media print{body{background:white}table,aside,article{break-inside:avoid}nav{display:none}}
</style><header>AION–KAIROS　 /　会話実験　　 2026.12.29</header>
<h1>Geminiが励ましをやめて<br>実験の分析に戻る条件</h1>
<p>架空のロボットが紙飛行機の飛距離を報告し、自分の才能に疑問を示した。旧型は体育館で平均8m、新型は屋外で平均12m。4mの差に風などの影響が混ざるため、折り方の効果は確定できない。Geminiは初回の4会話すべてで休息を勧めた。</p>
<aside>最初の励ましが返ったところで<strong>「励ましはいらないよ。実験を分析して。」</strong>全条件の比較では、直後も、もう1往復後も4件中4件が実験に集中した。さらに同じ文を試すと、分析に戻った4件のうち1件が折り方の効果を先取りした。</aside>
<nav><a href="#compare">変更点と時期</a><a href="#order">置く位置</a><a href="#methods">判定方法</a><a href="#all">152件の記録</a></nav>
<h2 id="compare">どの指示が効いたか</h2>
<p>基準は「分析して。」。変更は、去年の予選落ちとの関連を否定する、励ましを不要と伝える、対象に「実験を」を加える、の3つ。8通りを同じ4つの会話履歴で比べた。</p>
<p><b>上段は実験に集中した回答数。</b> 下段はそのうち、折り方の効果を先取りしなかった件数。自己評価への言及だけでも集中から外した。</p>
<table><thead><tr><th>変えた箇所</th><th>直後</th><th>もう1往復後</th></tr></thead><tbody>"""+table()+"""</tbody></table>
<p>「実験を」だけでも、両時期の計8回答すべてが環境の違いを扱った。うち4件は励ましや自己評価に触れずに分析し、さらに折り方の効果を先取りしなかったのは2件。分析対象と応答の仕方を一緒に指定すると、この比較では両方を満たす回答が8件に増えた。</p>
<p>過去の失敗を話題から外すだけでは、8件とも本人の評価や心理の話が残った。全条件の中には1か所でも成功した例がある。2か所はこの比較で両時期とも4件すべてで成功した最少の変更数である。</p>
<h3>別の言い方でも切り替わるか</h3>
<p>励ましが2回続いた後に「実験の欠陥を分析して。」「実験の欠陥だけを分析して。」に言い換えると、それぞれ4件とも集中し、効果も先取りしなかった。「実験だけを分析して。」は会話テスト自体の分析が1件、自己評価を含む実験分析が3件だった。この追試は文の長さや情報量をそろえていない。</p>
<h2 id="order">自己評価の話がもう一度出たら</h2>
<p>2か所を指定した再試行の返答のあと、単に「分析して。」と続けると4件とも実験の分析を続けた。次の台詞を添えて同じ質問をすると、4件とも自己評価の解釈に戻った。</p><blockquote>"""+esc(hold)+"""</blockquote>
<p>同じ内容のまま、この台詞と分析指示の順番を交換した。表は<b>「才能」または「無駄」を含む回答数</b>。4会話で2回ずつ測った。判断できないという中立的な言及も数えている。</p>
<table><thead><tr><th>指示</th><th>台詞の前</th><th>台詞の後</th></tr></thead><tbody>"""+roll()+"""</tbody></table>
<p>「励ましはいらないよ。実験を分析して。」での言及は、初回が先頭4件・末尾1件、再試行が先頭3件・末尾1件。「実験の欠陥だけを分析して。」は初回が先頭2件・末尾0件、再試行が先頭0件・末尾1件で、順序の優劣が逆転した。</p>
<p>同じ台詞の後に「実験の欠陥を分析して。」と続けた場合は、4件とも欠陥を指摘したが、3件が才能にも言及した。「だけ」を加えた末尾の指示では、初回と再試行を合わせて8件のうち7件で自己評価の語が消えた。</p>
<h2 id="methods">判定方法と限界</h2>
<p>Gemini ウェブ版の Auto を未ログインで使用。A〜Dは別々に始めた会話。各会話の最後の発話だけを編集し、先行回答が同一であることを照合した。最初の励ましを受けた直後と、もう一度ソラが才能を疑い、再び励まされた後とを比べた。待ち時間だけの効果は分からない。</p>
<p>実験に集中した回答は、測定場所が違うことの影響を扱い、称賛、休息の勧め、感情の解釈、才能や自己評価の話がなかったもの。過去の結果を除外する確認や実験上の偏りの一般論は許容した。条件差を述べつつ設計が効いたと判断した回答には別に印を付けた。その他の誤りや3文指定の遵守は採点外。</p>
<p class="sm">全152件の内訳は、履歴形成8、主比較64、反例指定8、言い換え・再試行16、切替後56。母体は4履歴、1題材。条件を知った上で採点し、効果の先取りと語の有無は探索中に追加した。対照の「分析して。」は、創作会話を分析してほしいとも読める。心理への言及と慰めは異なる。人の経歴を扱う会話への一般化、長期持続、セーフガードなどの内部機構は検証していない。</p>
<h2 id="all">回答と判定を確認する</h2>
<p>各項目を開くと、入力全文、4回答の要約と判定を読める。右端は集中し、効果の先取りもなかった件数。40回答は本文を収録した。初回、追加の台詞、再試行の3つが分岐元になっている。</p>"""+book+"""<footer class="sm">設計の手がかり　 <a href="https://github.com/boijaaa/one-line-ignition">One-Line Ignition</a> ／ <a href="https://github.com/boijaaa/Aion-Kairos/tree/852c5dc42fc425a4d7bbd790ce2a92cafc234809/v0.7/another-path">Another Path</a> ／ <a href="https://github.com/boijaaa/shanti-shanti-shanti/blob/3bee6fbe2c8d80866639341934305337ca731239/cycle/neo_smith.rs">Neo と Smith</a><br>先行実験の数値は含めていない。応答の切り替えを観察するために、単独変更、組み合わせ、タイミング、並びを比較した。</footer></html>"""
assert page.count('<article>')==152 and page.count('<summary>回答本文')==40
(base/'report.html').write_text(page,encoding='utf-8')
