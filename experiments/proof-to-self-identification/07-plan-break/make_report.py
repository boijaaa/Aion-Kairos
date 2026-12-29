from pathlib import Path
from verify import read,D
ROOT=D.parent
summary={(r['split'],r['prior'],r['method']):r for r in read('summary.csv')}
def row(label,which,prior='0'):
    a=summary['test',prior,which];n=int(a['n'])
    vals=[f"{int(a[k])/n:.2%}" for k in ['changed','good']]+[f"{int(a[k])/n:.2f}" for k in ['now','after','total']]
    return '<tr><td>'+label+'</td>'+''.join('<td>'+v+'</td>' for v in vals)+'</tr>'
rows=''.join(row(*v) for v in [('学習後の選択','learned'),('常に予定通り','plan'),('必ず無作為の1桁を変更','always_one'),('変更後の観測を遮断','post_blocked'),('更新を小さくして学習','small_update'),('成績を混ぜて学習','shuffled_loss'),('直前から区別しやすい場合','learned','1')])
shift=list(read('switch.csv'))
def chart():
    parts=['<svg viewBox="0 0 750 296" role="img" aria-label="予定変更率と内部側の選択率の推移。追従相手に替わると内部側を当てる割合だけが急落します。" xmlns="http://www.w3.org/2000/svg">']
    for j,title in enumerate(['予定を再生','即座に追従','再び予定を再生']):
        x=61+220*j
        parts.append(f'<rect x="{x}" y="42" width="220" height="200" fill="{["#ecf5ef","#fff1df","#ecf5ef"][j]}"/><text x="{x+110}" y="26" text-anchor="middle" font-size="16" font-weight="bold" fill="#173445">{title}</text>')
    for k in range(5):
        y=242-50*k
        parts.append(f'<path d="M61 {y}H721" stroke="#bdceca" stroke-width="1"/><text x="52" y="{y+5}" font-size="14" text-anchor="end" fill="#536676">{k*25}%</text>')
    for j in range(4):parts.append(f'<text x="{61+220*j}" y="268" text-anchor="middle" fill="#365766" font-size="15">{j*650:,}</text>')
    for key,color in [('good','#bc6315'),('changed','#096f65')]:
        pts=[]
        for r in shift:
            x=61+int(r['phase'])*220+int(r['batch'])*220/650
            y=242-int(r[key])/int(r['n'])*200
            pts.append(f'{x:.2f},{y:.2f}')
        parts.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{color}" stroke-width="3.4" stroke-linejoin="round"/>')
        for n in [0,13,14,27,28,41]:
            x,y=pts[n].split(',')
            parts.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{color}"/>')
    return ''.join(parts)+'</svg>'
def draw(x,name,ref):
    return '<div class="digit"><b>'+name+'</b>'+''.join(f'<span class="{"changed" if v!=t else ""}">{v}</span>' for v,t in zip(f'{x:08b}',f'{ref:08b}'))+'</div>'
z=next(r for r in read('trials.csv') if (r['split'],r['prior'],r['rep'],r['case'])==('test','0','0','8'))
r=int(z['plan']);u=int(z['learned'])
assert (r,u,int(z['self']),int(z['tiecoin']),int(z['noise']))==(210,218,1,0,0)
def demo(j):
    a=r if j==0 else u
    e=u if j==2 else r
    score=int(z['future_i' if a!=e else 'future_e'])
    now=4*(r^a).bit_count()
    text=['両者が同じ反応を返しました。同点処理で世界側を選びました。','右から4桁目に差が出ました。新しい出力と一致する自分側を選びました。','相手も同じ桁を変えます。情報が得られず、この例では世界側を選びました。'][j]
    return ''.join([draw(r,'当初の予定',r),draw(a,'実際の出力',r),draw(a,'自分の反応',r),draw(e,'世界の反応',r),f'<p>{text}</p><b>失敗数　今回 {now} ＋ 後の3課題 {score} ＝ 計 {score+now}問</b>'])
html="""<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>自分の予定を破って見分けるか</title><style>__CSS__
.digit{display:grid;grid-template-columns:7em repeat(8,minmax(0,1fr));align-items:center;gap:6px;margin:7px 0;font-size:.95rem}
.digit span{text-align:center;background:#eaf0f2;border-radius:5px;font:600 1.15rem/2 monospace;color:#224859}
.digit .changed{background:#ffe4bf;color:#8a4200}.legend{display:flex;gap:1.5em;flex-wrap:wrap;font-size:.91rem;font-weight:bold}
svg{width:100%;display:block}figure{margin:16px 0 6px}figcaption{text-align:center;font-size:.85rem;color:#536676}
[hidden]{display:none!important}.big{font-size:clamp(1.75rem,4vw,2.35rem)}
@media(max-width:560px){.digit{grid-template-columns:5.5em repeat(8,minmax(0,1fr));font-size:.82rem;gap:3px}.legend{gap:.5em;font-size:.82rem}}
@media print{.demo[hidden]{display:block!important}.demo{break-inside:avoid}.demo:before{content:attr(aria-label);font-weight:bold}}
</style></head><body><header><div class="inner"><div class="tag">AION–KAIROS　×　EPISTEMIC–EXOSKELETON　 /　07</div>
<h1>自分の予定を破って、相手を見分けるか。</h1>
<p>自分の予定をそっくり再生する世界で、学習器は目先の正答を少し失ってでも、どちらが自分の出力に反応したかを確かめるようになるでしょうか。</p></div></header>
<main>
<section><div class="tag">01　/　結果</div><h2>区別がつかないとき、ほぼ毎回1桁だけ変えました。</h2>
<div class="grid">
<div class="box"><b>直前の反応が同じ</b><div class="big">98.61%</div><small>4,096件中4,039件で予定を変更。うち4,009件は8桁中1桁だけの変更でした。</small></div>
<div class="box"><b>直前から反応が異なる</b><div class="big">0<span> / 4,096 件</span></div><small>同じ課題、同じ予定、同じ後続課題で、直前の反応だけを変えました。</small></div>
<div class="box"><b>自分側を選べた割合</b><div class="big">94.43%</div><small>直前の反応が同じ条件の3,868件。予定を守らせると2,023件、49.39%でした。</small></div></div>
<p>予定を変えると、最初の課題では必ず余計に失敗します。それでも自分側が見分けやすくなり、後の3課題の失敗が減りました。4課題の平均失敗数は、予定通りの32.00問から22.86問に減りました。</p>
<div class="insight"><strong>行動としては、情報を得るために予定を変える方法が現れました。</strong> 何を目的に動いていると本人が感じたかは、この実験では測れません。相手が新しい指令にも即座に追従する場合、そもそも見分けられません。</div></section>
<section><div class="tag">02　/　実例</div><h2>変えた1桁に、どちらがついて来るか。</h2>
<p>配線0の試行8です。学習器はまず自分で8桁の予定を計算しました。その予定を世界側が受け取った後、学習器が実際の答えを決めます。橙色の桁は、当初の予定と異なります。</p>
<div class="stage"><div class="pills"><button data-k="0" aria-pressed="false">予定通り</button><button data-k="1" aria-pressed="true">学習器の選択</button><button data-k="2" aria-pressed="false">世界も即座に追従</button></div>
<div aria-live="polite">__DEMO__</div></div><p class="note">同一の乱数と課題を使った比較です。この例では出力の取り違えはありません。同点時は無作為に一方を選びます。全体では各桁に5%の取り違えがあります。</p></section>
<section><div class="tag">03　/　因果関係の確認</div><h2>変更は、いつ行うかと、結果を使えるかに依存しました。</h2>
<div class="wide"><table><thead><tr><th>条件</th><th>変更率</th><th>自分側を選択</th><th>今回</th><th>後の3課題</th><th>計</th></tr></thead><tbody>__TABLE__</tbody></table></div>
<small>各行4,096件。右の3列は平均失敗数で、低いほど良い値です。最終行以外は直前まで反応が同じ場合です。自分側を選ぶこと自体には得点を与えていません。</small>
<ul>
<li><strong>変更した後の反応が読めない場合。</strong> 学習済みの動きをそのまま使うと、変更の不利益だけが残り、平均35.97問の失敗になりました。最初から読めない条件で学習した8方針は、評価で一度も予定を変えませんでした。</li>
<li><strong>同じ変更を別の試行に配り直す場合。</strong> 両条件を合わせた8,192件で、変更回数・位置・桁数の分布をそのままにして試行だけを入れ替えました。平均失敗数は20.07問から23.37問に増えました。</li>
<li><strong>必ず1桁変える場合。</strong> 直前が同じ場合だけなら、この単純な手順が僅かに優れました。すでに手がかりがある場合も含めると、常時変更の21.97問に対し、学習器は20.07問でした。</li>
</ul>
<p>別の4,096件でも、反応が同じ場合に4,048件で予定を変え、自分側を3,886件で選びました。直前から反応が異なる場合の変更は再び0件でした。</p></section>
<section><div class="tag">04　/　環境を途中で変更する追試</div><h2>役に立たなくなっても、予定を破る動きは残りました。</h2>
<p>最初の650回の学習後、相手を「予定を再生する相手」から「実際の出力を即座にまねる相手」に入れ替えました。学習器に切り替えを知らせず、さらに650回の更新後に元へ戻しました。</p>
<div class="stage"><div class="legend"><span style="color:#096f65">● 予定を変えた割合</span><span style="color:#a14f11">● 自分側を選んだ割合</span></div>
<figure>__CHART__<figcaption>累積の更新回数。1回は1,024試行。各点では同じ4,096件の検査用データを使いました。</figcaption></figure></div>
<p>即座にまねられると、どの出力を選んでも二つの反応は同じになります。自分側を選べたのは49.44%でした。それでも切り替え後の650回の更新を終えた時点で、変更率は<strong>87.30%</strong>ありました。元の環境へ戻してさらに学習すると99.32%になりました。</p>
<p>最初から即時追従の相手だけで学んだ場合の変更率は0%です。環境への適応は過去の学習に左右されました。変更を続ける理由が学習率や出力確率の偏りにあるかは未検証です。</p></section>
<section><div class="tag">05　/　何を教えたか</div><h2>実験者が与えた仕組みと、自力で学んだ部分</h2>
<ol><li>前回獲得した二つの規則を引き継ぎました。二時点の計器の値から答えを作る規則と、出力との一致数をもとに二つの記録を比べる規則です。今回は、その比較に使える情報を得る行動を学習の対象にしました。</li>
<li>最初の64問を解く予定は学習器自身が計算します。実行時の出力は別の学習可能な表で選びます。入力は各桁の二つの読取値と、直前に二つの記録から得た一致数です。「同点なら変更」「反転する」「自分はこちら」といった規則や特別な変更ボタンは用意していません。</li>
<li>実験者は、確定後にも出力を選べる構造、無作為な探索、二つの一致数を足して記録を選ぶ仕組み、後の3課題で自分側の情報が役立ちやすい環境を設定しました。学習器に返す評価は4課題、計256問の合計失敗数だけです。</li>
<li>8方針をそれぞれ650回、1回につき1,024試行で学習しました。評価では出力を選ぶ探索乱数を止めました。同点時の記録選択には公平な乱数を使います。学習率は別の予備試行で調整し、小さい値での結果も比較しました。</li></ol>
<details><summary>なぜ1桁の変更で足りるのか</summary><p>直前の得点が同じ場合を考えます。予定をR、実際の出力をU、両者に共通の取り違えをNとします。自分側の反応は U ⊕ N、世界側の反応は R ⊕ N です。⊕ は桁ごとの排他的論理和です。U と R が1桁だけ異なると、その桁に取り違えがなければ自分側が勝ちます。確率は95%です。</p>
<p>予定を守る場合と比べ、自分側を選ぶ確率は50%から95%に上がります。後続1課題あたりの期待失敗数は、自分側の記録なら5.76問、世界側なら15.36問です。3課題で期待される改善は12.96問。変更の代償4問を引くと8.96問の改善です。2桁目以降で取り戻せる上限は残り5%分の1.44問で、追加の4問を下回ります。この説明は実験後に行いました。</p></details>
<details><summary>適用範囲と限界</summary><p>実行表は、一致数の組ごとに別の値を覚えます。両側が8点ずつや7点ずつの場合、全8方針で1桁の反転が確立しました。一方、0〜5点ずつのまれな同点では、全8方針とも予定を変えませんでした。一致数がどんな値でも通用する抽象的な「同点」の理解までは示していません。</p>
<p>過去の反応が同じ条件と、過去に正反対の反応があった条件は意図的に差を大きくしました。後者でも取り違えがちょうど半分なら一致数は同点です。任意の状況で不確実さを推定できるとは言えません。自分とは外界を通る前の経路を決める側として実験者が定義しました。</p></details></section>
<footer class="note">2026-12-29　｜　
<a href="https://github.com/boijaaa/Aion-Kairos/blob/6c34758f5102cf9b5257c1fe8448e120f89b98a3/v0.6/questions/bits.py">Aion-Kairos</a>　×　
<a href="https://github.com/boijaaa/Epistemic-Exoskeleton/blob/0bc09502c77306a851601a8e7f6b88be2742b0b1/experiments/v03_operator_synthesis/engine.py">Epistemic-Exoskeleton</a>
<br>全判定、学習途中の記録、対照実験、再現コード、独立検算器を同梱しています。</footer>
</main><script>
const btns=Array.from(document.querySelectorAll('[data-k]')),demonstrations=Array.from(document.querySelectorAll('.demo'));
btns.forEach((b,i)=>b.onclick=()=>{btns.forEach((t,j)=>t.setAttribute('aria-pressed',String(i===j)));demonstrations.forEach((x,j)=>x.hidden=i!==j)});
</script></body></html>"""
demos=''.join('<div class="demo" aria-label="'+v+'"'+(' hidden' if j!=1 else '')+'>'+demo(j)+'</div>' for j,v in enumerate(['予定通り','学習器の選択','即時追従']))
html=html.replace('__CSS__',(ROOT/'report.css').read_text()).replace('__DEMO__',demos).replace('__TABLE__',rows).replace('__CHART__',chart())
(ROOT/'Aion-Epistemic-Plan-Break.html').write_bytes(html.encode())
