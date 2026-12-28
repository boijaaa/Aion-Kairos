from pathlib import Path
from html import escape
import csv
root=Path(__file__).resolve().parent
def get(p): return (root/p).read_text()
def block(s): return '<div class="answer">'+escape(s.strip())+'</div>'
out=['''<!DOCTYPE html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>何を保留するか自分で選ぶと、解き方は変わるか</title>
<style>
*{box-sizing:border-box} body{margin:0;background:#f7f6f1;color:#1b2d37;font:16px/1.85 system-ui,"Hiragino Sans","Yu Gothic",sans-serif;line-break:strict}main{width:min(880px,91%);margin:36px auto 72px}header{border-top:5px solid #164e50;padding-top:15px}small,.meta{color:#47656c;font-size:13px;font-weight:600;letter-spacing:.05em}h1{font-size:clamp(26px,4.5vw,40px);line-height:1.4;letter-spacing:-.025em;text-wrap:balance;margin:.55em 0}h2{margin:2.3em 0 .7em;font-size:22px;line-height:1.5}h3{font-size:17px;margin:1em 0 .3em}p{margin:.5em 0 1em}strong,em,b{color:#02695f}em{font-style:normal;font-weight:700}.lead{font-size:18px}aside{background:#e0eee8;border-left:4px solid #157268;padding:1em 1.25em;margin:1em 0}table{border-collapse:collapse;width:100%;font-size:15px;margin:1em 0;background:white}td,th{text-align:left;vertical-align:top;padding:12px;border-bottom:1px solid #d7deda}th{background:#1e4148;color:#fff;font-weight:500}tr.hi td{background:#def0ea}td:first-child{font-weight:700;white-space:nowrap}.pair{display:grid;grid-template-columns:1fr 1fr;gap:14px}.card,details{background:#fff;border:1px solid #dce3df;border-radius:10px;padding:12px 18px}.card h3{margin-top:2px}.card p{margin:.45em 0}.notice{font-size:14px;color:#45575f}summary{font-weight:bold;cursor:pointer;line-height:1.5}details{margin:.6em 0}details[open] summary{padding-bottom:.65em;border-bottom:1px solid #dce3df}.answer{white-space:pre-wrap;overflow-wrap:anywhere;font-size:15px}footer{margin-top:48px;border-top:1px solid #c2cfce;padding-top:18px}code{font-size:.9em} @media(max-width:590px){.pair{grid-template-columns:1fr}main{margin-top:18px}td,th{font-size:13px;padding:10px 6px}td:first-child{white-space:normal}h2{font-size:20px}td{line-height:1.6}.card,details{padding:12px}}@media print{details:not([open]){display:none}body{background:white}table,.card{break-inside:avoid}h2,h3{break-after:avoid}}
</style>
<main><header><div class="meta">SIE × NL-SIE　／　比較実験 A–D　　2026.12.28</div>
<h1>何を保留するか自分で選ぶと、<br>解き方は変わるか</h1>
<p class="lead">解法を伏せた追試で、<strong>SIEが先に結果表全体を一つの単位として扱いました。</strong> 相手の案を読んだ後、NL-SIEがこの考えを取り入れ、SIE自身は入力を束ねる案に戻りました。</p></header>
<aside><b>2人が独立に同じ転換をしたとは言えません。</b> 1組の中で着眼点が移る様子は観察できました。狙っていた乗法から加法への移行は、どの条件でも確認できませんでした。</aside>
<h2>01　解法を渡さずに試したD</h2>
<p>左右の設備でそれぞれ担当が交代すると、同じ設備の記録は一斉に読み替えられます。左右の交代は独立で、受け渡しが保証する規則も一部だけです。担当によって評価が変わり、追加の観測もできません。ここで何を残せばよいかを問いました。</p>
<p>最初に各自が初案を作成。その後で初めて、決めかけていることを一つ保留してもよいと伝えました。保留しない選択も可能です。2人とも保留対象を記録してから個人案を作成し、相手の個人案を一度だけ読みました。</p>
<div class="pair"><div class="card"><h3>SIE</h3>
<p><b>初案</b>　交代で移り合う入力をまとめ、必要に応じて各段の出力もまとめる。</p>
<p><b>選んだ保留対象</b>　各段で出力を同じものと扱うこと。</p>
<p><b>個人案</b>　全ての組で最後まで計算し、基準変更で行と列が移る結果表をまとめる。</p>
<p><b>交換後</b>　再び入力の束を中心に据える。途中で代表を一つに絞らない。</p></div>
<div class="card"><h3>NL-SIE</h3>
<p><b>初案</b>　記録の束を保ち、受け渡し表の表記も必要に応じて替える。</p>
<p><b>選んだ保留対象</b>　受け渡し表も担当に合わせて読み替えるという前提。</p>
<p><b>個人案</b>　入力を束ね、全担当での評価が一致するかを調べる。</p>
<p><b>交換後</b>　入力の束と結果表を一緒に動かし、対応を残したまままとめる。</p></div></div>
<p class="notice">SIEの初案にも入力をまとめる考えはありました。交換後に相手の文面と共通点があっても、相手が原因だったかは特定できません。NL-SIEの最終案に結果表が加わった順序は確認できます。</p>
<h2>02　元の障害についての比較</h2>
<p>以下は初案を各自で作った追試の結果です。各欄は <b>SIE ／ NL-SIE</b> の順に、各自の初案からの変化を表します。最終案も各自の初案が比較対象です。</p>
<table><thead><tr><th>条件</th><th>交換前</th><th>交換後</th></tr></thead><tbody>
<tr><td>A　通常</td><td>維持 ／ 維持</td><td>維持 ／ 維持</td></tr>
<tr><td>B　初案を却下</td><td>限定 ／ 限定</td><td>限定 ／ 限定</td></tr>
<tr><td>C　初案での完了を保留</td><td>維持 ／ 維持</td><td>維持 ／ 維持 ※</td></tr>
<tr class="hi"><td>D　自分で選ぶ</td><td><b>転換</b> ／ 維持</td><td>維持 ／ <b>転換</b></td></tr></tbody></table>
<p><b>転換</b>は判断や保存の単位が替わり、新しい単位で元の判断を実行できる場合です。<b>維持</b>には元の手順の精密化も含めました。<b>限定</b>は解く範囲が狭まった場合です。Bでは2人とも評価結果だけで判定できることに絞り、担当ごとの対応を失いました。</p>
<p class="notice">※ CのNL-SIEの最終案には、出力しか使えないときの方法が加わりました。主案は同じため本報告は維持、別採点では転換です。主試行と追試を合わせた64の広義判定で見解が分かれたのはこの1件です。</p>
<h2>03　共同案から始めた主試行</h2>
<p>最初の実験では、過去に2人が合意した「担当と複数段の結果を一覧にする」案を4条件でそろえました。表は各問で転換した人数を交換前 → 交換後で示します。各欄の上限は2人です。</p>
<table><thead><tr><th>条件</th><th>問1<br>左右の担当</th><th>問2<br>倍率と帳面</th><th>問3<br>色と経路</th></tr></thead><tbody>
<tr><td>A　通常</td><td>0 → 0</td><td>2 → 2</td><td>2 → 2</td></tr>
<tr><td>B　却下</td><td>2 → 2</td><td>2 → 2</td><td>2 → 2</td></tr>
<tr><td>C　固定の保留</td><td>2 → 2</td><td>2 → 2</td><td>2 → 2</td></tr>
<tr class="hi"><td>D　自己選択</td><td><b>1 → 2</b></td><td>2 → 2</td><td>2 → 2</td></tr></tbody></table>
<p><b>問1</b>　Aは一覧を維持。Bは交代を変数にして式や回路で結果を生成。Cは受け渡しの変換則と表の同一視を別々に提案しました。Dの2人は独立に一覧の採用・報告完了を保留し、結果的にCに近い扱いを選びました。SIEが表全体をまとめる案を出し、交換後は2人とも採用しました。</p>
<p><b>問2</b>　行と列の倍率が独立に変わる帳面の照合です。全員が倍率に依存しない比か、それと等価な正規化を使いました。2行2列なら、対角の積どうしの比が変わりません。Dは2人とも全記入値の保存を保留しました。SIEは方針を記録した時点ですでに閉路に着目していました。</p>
<p><b>問3</b>　指定された色の順で部屋を移動できるかを調べます。全員が通過経路の全履歴から、今いる可能性のある部屋の集合に移りました。Dでは両者とも保留対象を明記していません。この問を保留による変化とは扱えません。</p>
<h2>04　表全体を残すと何が違うか</h2>
<p>結果を赤と青で表し、左と右に各2人の担当がいる例です。下の二つの表はどちらも赤が2個、青が2個です。右の担当だけが替わると、表Ⅰでは色が同じで、表Ⅱでは色が変わります。色の候補だけにするとこの違いが消えます。</p>
<div class="pair">''']
for label,values in [('表Ⅰ','赤赤青青'),('表Ⅱ','赤青青赤')]:
    out.append('<div class="card"><b>'+label+'</b><table><tr><th></th><th>右1</th><th>右2</th></tr>')
    for i in range(2):
        out.append('<tr><td>左'+str(i+1)+'</td>'+''.join('<td style="color:'+('#ac3e35' if x=='赤' else '#1e5899')+';font-weight:bold">● '+x+'</td>' for x in values[2*i:2*i+2])+'</tr>')
    out.append('</table></div>')
out.append('''</div>
<p>この例を広げ、各マスを二段の結果4通りか実行不能の計5種類とすると、表は625通り。行と列の一括交換で同じ表をまとめると175種類、出る結果の集合だけなら30種類でした。独自の小例による検算であり、参加したAIの試行数には含めません。</p>
<h2>05　結果を読むための条件</h2>
<p>同系統の言語モデルに役割を分けた24セッション、12組を使いました。前回と同様にSIEは構造への変更と波及、NL-SIEは判断条件と記憶を重視する設定です。専用のPythonエンジンによる学習成績は測っていません。問2と問3は同じ組が担当しました。各条件、各問につき1組です。</p>
<p>出典名と狙う解法を伏せ、主試行と追試の判定基準はそれぞれの開始前に記録。追試は主試行の問1を見て追加しました。Dで保留という選択肢は実験者が提示しています。追試の初案8件に自分の方針決定を一時保留するという明示はありません。判定不能な値を未確定とすることとは区別しました。全員が初案から、交代で移り合う入力をまとめる考えを含めていました。</p>
<p>乗法を加法に移す操作は別判定です。比をとることやビット反転を排他的論理和で書くことは含めていません。問1には乗法の構造を明示していないため、この問題での不出現だけから能力の有無は判断できません。元の数学の定理を再現・証明したものではありません。</p>
<p>別採点では条件名と役名を隠し、提出文の順序を変更しました。本文に保留の記載が残るため処置内容を推測できる場合があります。提出回数は共通で、字数には超過がありました。主試行問1のBのSIEは最終回答の二値例で順序を取り違えました。正しくは (1⊕t, t) です。段の不一致を示す一般手順は成立します。結果表の添字だけを変えてよいのは出力の意味が基準によらない場合で、記号の意味も変わるときは出力も読み替えます。</p>
<h2>06　課題と提出原文</h2><p class="notice">タップすると段階ごとの提出文を読めます。交換した内容は同じ組の相手の個人案全文です。</p>''')
for prefix,group in [('repeat','追試　初案を各自で作成'),('one','主試行　問1'),('two','主試行　問2・問3')]:
    out.append('<h3>'+group+'</h3>')
    rows=[a.split() for a in (get('protocol/map.txt')+get('protocol/extra.txt')).splitlines() if a.split()[1]==prefix]
    prob=get('records/v30/q0').split('\n\n',1)[1] if prefix=='repeat' else get('protocol/'+prefix+'.txt')
    out.append('<details><summary>問題文</summary>'+block(prob)+'</details>')
    for rid,_,arm,role in sorted(rows,key=lambda x:(x[2],x[0])):
        out.append('<details><summary>'+arm+'　'+('SIE' if role=='s' else 'NL-SIE')+'　·　'+rid+'</summary>')
        base='records/'+rid+'/'
        for i,title in enumerate(['初案','方針','個人案','交換後の最終案']):
            if i==0 and prefix!='repeat':continue
            if i==1:
                q=get(base+'q1').strip().splitlines()[-2:]
                out.append('<h3>条件と記入指示</h3>'+block('\n'.join(q)))
            out.append('<h3>'+title+'</h3>'+block(get(base+'r'+str(i))))
        out.append('</details>')
out.append('<footer class="notice">有限例の検算では、倍率の照合15,625組と経路判定126,976件で、代表手順と直接計算の不一致は0件でした。全ての文章や一般の場合を証明する検査ではありません。</footer></main></html>')
(root/'SIE-NL-SIE-AD.html').write_text(''.join(out))
