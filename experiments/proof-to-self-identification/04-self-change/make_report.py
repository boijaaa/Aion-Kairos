"""Create an offline Japanese report using exact recorded observations."""
import csv
from pathlib import Path
root=Path(__file__).resolve().parent
def load(name):
    with (root/'results'/name).open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
curves=load('curve.csv')
scores={r['mode']:r for r in load('summary.csv')}
def graph():
    def X(t):return 45+int(t)*12
    def Y(v):return 246-12*float(v)
    s='<svg viewBox="0 0 725 290" role="img" aria-label="48手の平均失敗数。内部変更と外部変更は曲線が完全に重なり15.84から4.83へ低下。反復を禁じると15.29。">'
    for v in (0,4,8,12,16):
        y=Y(v)
        s+=f'<path d="M45 {y} H621" stroke="#d8e4e0" /><text x="32" y="{y+5}" text-anchor="end">{v}</text>'
    for i in range(0,49,8):
        s+=f'<text x="{X(i)}" y="272" text-anchor="middle">{i}</text>'
    s+='<text x="12" y="23">平均失敗数（64問中）</text><text x="646" y="272">手数</text>'
    for key,color,style,dy in [('locked','#73838b','stroke-dasharray="6 5"',-9),('ban_after_rise','#ab4d27','',10),('inside','#00695f','',5)]:
        pts=' '.join(f"{X(r['step'])},{Y(r[key]):.3f}" for r in curves)
        val=float(curves[-1][key])
        s+=f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="3" {style}/><circle cx="621" cy="{Y(val)}" r="4" fill="{color}"/><text font-weight="bold" fill="{color}" x="633" y="{Y(val)+dy}">{val:.2f}</text>'
    return s+'</svg>'
def row(vals):
    return '<tr>'+''.join('<td>'+str(v)+'</td>' for v in vals)+'</tr>'
def score(name):return f"{float(scores[name]['final']):.2f}"
def report():
    online=''.join(row([f"{int(r['episodes']):,}",f"{float(r['final']):.2f}",f"{100*float(r['repeat_rate']):.1f}%",r['perfect']]) for r in load('online.csv'))
    controls=''.join(row([label,score(key)]) for key,label in [
    ('inside','内部の質問先と次の出力先が変化'),('fixed_dispatch','内部の質問先だけが変化'),('heuristic','比較用に「悪化時は反復、それ以外は無作為」と指定'),('random','記号を無作為に選ぶ'),('shuffled_train','学習時に次の失敗数をシャッフル'),('yoked_losses','別試行の失敗履歴を見せる'),('donor_actions','別試行の記号列をそのまま再生'),('no_symbol','直前に選んだ記号を隠す'),('no_previous_loss','直前の失敗数を隠す'),('last_only','今の失敗数だけを見せる'),('resample','記号の効果を毎回無作為に変える'),('one_way','反転を固定値の代入に変える'),('unequal','8区分の配点を不均等に変える')])
    html=f"""<!doctype html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>自分が変わったのか、世界が変わったのか</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#fafbf8;color:#17343e;font:16px/1.88 system-ui,"Yu Gothic",sans-serif;font-variant-numeric:tabular-nums}}
header{{background:#13343f;color:white;padding:40px 0 33px;border-top:6px solid #3fbb9d}}main,.inner,nav{{max-width:880px;padding:0 32px;margin:auto}}header p{{color:#e1eeef;max-width:740px}}
h1,h2{{font-family:"Yu Mincho","Noto Serif CJK JP",serif;letter-spacing:-.02em;line-height:1.5;margin:12px 0}}h1{{font-size:clamp(25px,4vw,40px)}}h2{{font-size:clamp(22px,3vw,28px)}}h3{{margin:23px 0 6px;font-size:18px}}p{{margin:9px 0 15px}}.num,.tag{{font-size:12px;font-weight:700;letter-spacing:.1em}}.tag{{color:#98e6cc}}.num,strong,summary,a{{color:#00695f}}.warn{{color:#a04022}}nav{{display:flex;gap:7px 20px;flex-wrap:wrap;padding-top:12px;padding-bottom:12px;font-size:14px;border-bottom:1px solid #ccd9d9}}a{{text-underline-offset:4px}}section{{padding:32px 0 25px;border-bottom:1px solid #ccd9d9}}.note,footer{{color:#4b646c;font-size:14px}}
table{{width:100%;border-collapse:collapse;font-size:14px;text-align:right;margin:16px 0}}td,th{{padding:8px;border-bottom:1px solid #d6e0e0}}th{{background:#e5edeb}}th:first-child,td:first-child{{text-align:left}}tbody tr:nth-child(even){{background:#f1f6f4}}.box{{padding:15px 18px;background:#e7f3ee;border-left:4px solid #007361;margin:17px 0}}.rust{{background:#fbefe8;border-color:#b25830}}figure{{margin:22px 0;border:1px solid #dae4e2;background:white;padding:17px 19px;border-radius:12px}}svg{{display:block;width:100%;font:15px system-ui,sans-serif;fill:#425b66}}figcaption{{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px}}figcaption b:before{{content:"";display:inline-block;width:17px;border-top:3px solid currentColor;margin:0 6px 4px 0}}summary{{font-weight:700;cursor:pointer}}details{{padding:9px 0}}footer{{padding:24px 0 44px}}code{{font-size:.9em;overflow-wrap:anywhere}}li{{margin:6px 0}}ol{{padding-left:1.5em}}
@media(max-width:570px){{main,.inner,nav{{padding-left:16px;padding-right:16px}}header{{padding:26px 0 22px}}body{{font-size:15px}}section{{padding:23px 0 18px}}td,th{{font-size:13px;padding:6px 4px}}figure{{padding:10px 6px}}svg{{font-size:19px}}}}
@media print{{header{{background:white;color:#16313f;padding:10px 0}}header p,.tag{{color:inherit}}body{{font-size:10.5pt}}nav{{display:none}}section{{padding:13px 0}}h2,h3{{break-after:avoid}}table,figure,.box{{break-inside:avoid}}}}
</style></head>
<body><header><div class="inner"><div class="tag">AION–KAIROS　×　EPISTEMIC EXOSKELETON　 /　04</div>
<h1>自分が変わったのか、世界が変わったのか</h1>
<p>自分を変更できると知らされず、失敗数だけを観測する学習器は、悪化した直後に同じ記号を出して状態を戻すようになった。ところが、変化をすべて外側に移しても、学習器が経験する履歴はまったく同じだった。</p></div></header>
<nav><a href="#result">結果</a><a href="#how">実験設計</a><a href="#twin">内外の識別</a><a href="#online">ゼロからの学習</a><a href="#limits">成立条件</a></nav><main>
<section id="result"><div class="num">01　結果</div><h2>悪化したら、同じ記号をもう一度出す</h2>
<p>学習器には16種類の記号と、64問のうち何問失敗したかという数だけを渡した。記号の意味、変更先、状態の戻し方、自分に変更可能な部分があることは教えていない。各試行の長さは48手で、途中の最良値には戻さず最終手で採点した。</p>
<figure><figcaption><b style="color:#00695f">内部変更と外部変更（重なる）</b><b style="color:#ab4d27">悪化後の反復を禁止</b><b style="color:#73838b">両方固定</b></figcaption>{graph()}<div class="note">8回の独立学習について各512試行、全4,096試行の平均。失敗数が少ないほどよい。</div></figure>
<p>内部が変わる条件では、平均失敗数は <strong>15.84件から4.83件へ、69.5%減少</strong>した。4,096試行のうち3,751試行で改善し、266試行は同点、79試行は悪化した。最終手で全問正解は925試行だった。</p>
<table><thead><tr><th>直前の変化</th><th>観測回数</th><th>次に同じ記号を選んだ割合</th></tr></thead>
<tbody><tr><td>失敗が増えた</td><td>43,317</td><td><strong>98.47%</strong></td></tr><tr><td>変わらなかった</td><td>94,605</td><td>37.31%</td></tr><tr><td>失敗が減った</td><td>54,590</td><td>0.05%</td></tr></tbody></table>
<p>悪化後に次の1手で元の失敗数まで戻ったのは90.96%。内部の切り替えで、同じ記号が次には別の場所へ届く場合があるため、反復が常に復元になるわけではない。上表は次の手がある場面だけを数えた。</p>
<div class="box">悪化直後の反復だけを禁止し、その手を別の記号に置き換えると、最終的な失敗数は <b>15.29件</b>になった。無介入で得た改善幅の約95%が失われた。</div>
<p class="note">これは反復を禁じた場合の全経路への介入効果である。反復した個々の手が、単独で改善の95%を生んだという分解ではない。</p></section>
<section id="how"><div class="num">02　実験設計</div><h2>どこまで教えずに始められたか</h2>
<p>前回の「演算を追加・削除・置換する」という操作を学習器から外した。今回は内部の値を読む機能も書き込む機能もない。学習器が選べるのは、意味の表示がない0〜15のうち1個だけである。</p>
<ol><li><b>問題を解く部分。</b> Epistemic-Exoskeleton で異なる二つの論理式を作った。1問だけ質問し、別の入力で答えを予測する。二つの質問先の一方には式を区別できる入力が存在し、もう一方にはない。Aion-Kairos の <code>choose</code> と <code>keep</code> で質問選択と仮説の絞り込みを行う。</li>
<li><b>変わりうる部分。</b> 8区分ごとにどちらへ質問するかを決める内部の8ビットがある。同じ8ビットが、16記号を2個ずつ組にしたときの送り先の順番も決める。したがって、ある記号を出すと、次に同じ記号を出したときの効果まで変わりうる。</li>
<li><b>隠れた接続。</b> 送り出した信号は、試行ごとに無作為に決めた対応先のビットを反転させる。16か所のうち8か所は上記の内部規則に使われ、ほかの8か所は採点に影響しない。試行内では対応を固定する。どこにつながったかは観測できない。</li>
<li><b>与えた学習則。</b> 直前の失敗数、自分が出した記号、現在の失敗数をそのまま履歴とし、各記号を次に出したときの失敗数の平均を推定する。予測失敗数の低い記号を高い確率で選ぶ。「悪化したら繰り返す」という条件分岐は与えない。</li></ol>
<p>主実験では無作為に記号を出した16,000試行分の経験から予測表を作り、評価時には予測表を固定した。変化するのは質問先と送り先を決める内部規則である。学習前の経験収集も自分で行う条件は後述する。</p>
<div class="box rust"><b>「変更できることを教えない」と「変更可能な経路を作らない」は別の条件である。</b> 反転と配線、学習方法は実験者が設計した。経路そのものを学習器が作り出したとはいえない。内部・外部を両方固定すれば、記号をいくら出してもこの課題の失敗数は変わらない。</div>
</section>
<section id="twin"><div class="num">03　内部規則の移植</div><h2>同じ履歴を生む二つの世界</h2>
<p>一方では学習器の内部の質問先と送り先を変えた。もう一方では内部を最初の状態で固定し、外側で質問先の接続と記号の配線を入れ替えた。初期条件と乱数を対応させると、<strong>4,096試行、196,608手すべてで記号、実際の送信先、失敗数が一致</strong>した。</p>
<table><thead><tr><th>どこを変更したか</th><th>最終時</th><th>内部だけ移植</th><th>内部だけ初期化</th></tr></thead>
<tbody><tr><td>自分の内部</td><td>4.83</td><td><strong>4.83</strong></td><td>15.84</td></tr><tr><td>外部の接続</td><td>4.83</td><td>15.84</td><td><strong>4.83</strong></td></tr></tbody></table>
<p class="note">数値は64問中の平均失敗数。移植では変更後の内部規則だけを同じ課題・初期の外部環境に置いた新しい解答器へコピーし、次の記号を出さずに採点した。初期化では外部をそのままにして内部規則だけを元に戻した。別課題への転用試験ではない。</p>
<h3>なぜ失敗数だけでは区別できないのか</h3>
<p>内部の入れ替えを I、外部の入れ替えを E とする。2回入れ替えると元に戻るため、実際に質問と送信に効くのは各ビットの I ⊕ E だけである。内部で変更した量を Δ とすると、</p>
<div class="box"><b>(I ⊕ Δ) ⊕ E ＝ I ⊕ (E ⊕ Δ)</b></div>
<p>最初の有効な接続が等しく、同じ履歴と乱数から同じ記号を選ぶなら、次の失敗数も有効な接続も等しい。これを繰り返せば、どれだけ観測を続けても履歴は等しい。この2条件の区別には、内部だけの移植など、対称性を崩す別の観測が必要になる。</p>
</section>
<section id="online"><div class="num">04　事前経験のない追試</div><h2>最初は偶然だった行動が、繰り返されるようになった</h2>
<p>今度は空の予測表から始め、最初の記号から自分で選ばせた。各手の失敗数を受け取ってから、その履歴の予測だけを更新した。下表は各時点で更新を止め、毎回同じ評価用の2,048試行を解かせた結果である。評価の記録を学習に戻していない。</p>
<table><thead><tr><th>学習試行数</th><th>平均失敗数</th><th>悪化直後の反復</th><th>全問正解の試行数</th></tr></thead><tbody>{online}</tbody></table>
<p>事前に成功例を受け取らなくても、悪化直後に同じ記号を使う行動が増えた。試行ごとに配線と課題の条件が変わるため、特定の正しい記号列を記憶するだけではこの結果は再現しにくい。</p>
<h3>どの履歴を残すかも選べるか</h3>
<p>別の追試では、失敗数と記号を交互に並べた列の末尾から0〜5個のどれを使うか、次の失敗数の予測誤差だけで選ばせた。8回中6回は直前の失敗数・記号・今の失敗数の3個を選び、平均失敗数は6.88件。残る2回は今の失敗数だけを選び、15.84件だった。少し予測が正確になることと、次の行動をうまく選べることは常に一致しない。</p>
</section>
<section id="limits"><div class="num">05　対照と限界</div><h2>反復が効かない条件もあった</h2>
<table><thead><tr><th>条件</th><th>平均失敗数</th></tr></thead><tbody>{controls}</tbody></table>
<p><b>記号の送り先まで自分で変える必要はなかった。</b> 質問先だけが変わり、記号の送り先が変わらなければ3.35件まで下がった。元の条件では、直前に出した記号の送り先自体が入れ替わった悪化場面3,781件のうち、次の手で元の失敗数に戻ったのは377件だった。</p>
<p><b>一般的な自己修正法とはいえない。</b> 同じ記号を繰り返しても元に戻らない仕組みに変えたり、記号の効果を毎回変えたりすると、改善はほぼ消えた。明示した単純な比較規則でも4.62件まで下がった。学習した方式がそれを上回った証拠はない。</p>
<p><b>新しい回路の役割。</b> 学習には1〜3演算、評価には4演算の重複しない式を使った。ただし各区分は、二つの仮説を区別できれば失敗0件、できなければ4件になるよう構成している。学習器から見ると両方とも「誤っている質問先の数の4倍」という同じ関数である。配点を変えた追試では未経験の失敗数が現れ、同じ表をそのまま使うと失敗した。</p>
<div class="box"><b>結論。</b> この系では、失敗数と自身の記号履歴から、隠された可逆的な変化を利用して将来の応答を改善できた。一方、観測上は外部を動かした場合と同じ結果を作れる。自分という概念の獲得、自分の変更箇所の特定、学習則の発明、物理的に存在しない変更経路の創出は示していない。</div>
<details><summary>再現条件とファイル</summary>
<p>主実験は8個の乱数シード、各16,000試行の事前経験、各512試行の評価。1試行48手。1手につき8区分×4組×2通りの正解候補＝64問。評価には8ビットの目標256通りをシードごとに各2回使用した。温度は簡略化した予備系で5値を比較して0.5に決めた。反復禁止では該当する記号を別のものに変更した。</p>
<p>64問の質問選択を先に実行して得た個数表を再利用した。再検査では保存した式を別の評価器で計算し、全試行の履歴を再構成した。再現用ファイルの <code>results/summary.csv</code>、<code>results/traces.csv</code>、<code>results/online.csv</code>、<code>results/history.csv</code> に各結果を収録。個別のシード別成績も参照できる。</p></details>
</section><footer>参照したソース　
<a href="https://github.com/boijaaa/Aion-Kairos/blob/6c34758f5102cf9b5257c1fe8448e120f89b98a3/v0.6/questions/bits.py">Aion-Kairos の質問選択</a> ／ <a href="https://github.com/boijaaa/Epistemic-Exoskeleton/blob/0bc09502c77306a851601a8e7f6b88be2742b0b1/experiments/v03_operator_synthesis/engine.py">Epistemic-Exoskeleton の式の生成</a><br>再現用一式には実験コード、結果、出典とライセンスを収録した。</footer></main></body></html>"""
    (root/'Aion-Epistemic-Self-Change.html').write_bytes(html.encode('utf8'))
if __name__=='__main__':report()
