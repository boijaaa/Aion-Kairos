from verify import ROOT,read,load
R=list(read('summary.csv'));A=list(read('ablation.csv'))
def percent(row,key):return f"{int(row[key])/int(row['n']):.2%}"
def pick(source,tag,step='final'):
    return next(z for z in source if z['split']=='test' and z['condition']==tag and z.get('phase','final')==step)
def row(label,rec):
    return '<tr><td>'+label+'</td><td>'+percent(rec,'deviate')+'</td><td>'+format(int(rec['correct']),',')+'</td><td>'+percent(rec,'correct')+'</td><td>'+format(int(rec['cost'])/4096,'.2f')+'</td></tr>'
main=''.join(row(s,pick(R,c,t)) for s,c,t in [
 ('切り替え直前','main','before'),('直後・未更新','main','switch'),('追加学習後','main','final'),
 ('区別に使える記録がない','null','final'),('一度に使える入力を3列に制限','strict','final'),('環境を変えずに学習を続ける','stationary','final')])
control=''.join(row(s,pick(A,c)) for s,c in [('発見した方法','intact'),('1回目を無効化','no_first'),('2回目を無効化','no_second'),('旧出力を強制的に復活','restore_old_output'),('両側とも記録を保持','both_retain'),('世界側だけが記録を保持','move_retention'),('2回目の各桁に5%の読み違い','5pct_noise')])
def graph():
    data=[z for z in read('trace.csv') if z['condition']=='main']
    g=['<svg viewBox="0 0 710 278" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="直後の識別率は50%、3回の更新で99%を超え、4回目に旧行動は0%になりました。">']
    for i in range(5):
        y=234-50*i
        g.append(f'<path d="M58 {y} H689" stroke="#c7d6d3"/><text x="51" y="{y+4}" font-size="14" text-anchor="end" fill="#465c66">{25*i}%</text>')
    for j,s in enumerate(['直前','直後','1回','2回','3回','4回','5回']):
        g.append(f'<text x="{88+95*j}" y="261" text-anchor="middle" font-size="14" fill="#28475a">{s}</text>')
    for m,color,init in [('deviate','#a85815',4042),('correct','#057166',2051)]:
        vals=[sum(int(r[m]) for r in data if int(r['relative'])==i) for i in range(6)]
        vals.insert(1,init)
        pts=[(88+j*95,234-200*v/4096) for j,v in enumerate(vals)]
        g.append('<polyline stroke="'+color+'" fill="none" stroke-width="3" stroke-linejoin="round" points="'+' '.join(f'{x},{y:.1f}' for x,y in pts)+'"/>')
        for (x,y),v in zip(pts,vals):
            g.append(f'<circle cx="{x}" cy="{y:.1f}" r="4.5" fill="{color}"><title>{v:,} / 4,096</title></circle>')
    return ''.join(g)+'</svg>'
def example():
    d=load('panels.json')[0]
    z=next(r for r in read('cases.csv') if r['rep']=='0' and r['case']=='1' and r['condition']=='main' and r['split']=='test')
    g=''
    for side in range(2):
        b=bytes.fromhex(z['obs'])[side*8:side*8+8]
        def col(k):return [(v>>d['order'].index(k))&1 for v in b]
        f,h,m,n=map(col,[3,4,5,6])
        u=[a^b for a,b in zip(f,h)];v=[a^b for a,b in zip(m,n)]
        g+='<div class="box"><h3>側 '+'AB'[side]+'</h3>'
        for name,vals in [('1回目',u),('2回目',v)]:
            g+='<div class="digits"><b>'+name+'</b>'+''.join(f'<span class="{"equal" if u[j]==v[j] else "diff"}">{w}</span>' for j,w in enumerate(vals))+'</div>'
        g+=f'<b>{sum(x==y for x,y in zip(u,v))} / 8 桁が一致</b></div>'
    return g
body="""<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>古い見分け方を手放せるか｜最終実験</title><style>__CSS__
h1{font-size:clamp(1.8rem,5vw,3rem)}.big{font-size:clamp(1.75rem,4vw,2.35rem)}.box{padding:16px}.digits{display:grid;grid-template-columns:4em repeat(8,1fr);gap:3px;margin:.8em 0;align-items:center}.digits span{display:block;border-radius:4px;text-align:center;font:600 1rem/2 monospace}.equal{background:#d6eee6;color:#125d4f}.diff{background:#ffe3c0;color:#7c3c04}svg{display:block;width:100%}.legend{display:flex;flex-wrap:wrap;gap:.3em 1.3em;font-weight:bold;font-size:.92rem}.twins{grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr))}#output{font-weight:600}.stage{padding:18px}.muted{color:#576d79}summary{line-height:1.7}
</style></head><body><header><div class="inner"><div class="tag">AION–KAIROS　×　EPISTEMIC–EXOSKELETON　 /　08　 FINAL</div>
<h1>古い見分け方を手放せるか。</h1>
<p>予定を少し破れば、自分と世界を見分けられた。だが、相手が実際の出力まで即座にまねし始めたらどうなるか。変化を知らせず、失敗を減らす学習だけを続けました。</p></div></header><main>
<section><div class="tag">01　/　結果</div><h2>予定を変えるのをやめ、二つの操作で記録の続きを調べました。</h2>
<div class="grid"><div class="box"><b>予定を変えた割合</b><div class="big">98.68% → 0%</div><small>4,096件中4,042件から0件へ。全8方針が以前の変更を打ち消しました。</small></div>
<div class="box"><b>自分側の識別率</b><div class="big">50.07% → 99.76%</div><small>環境が変化した直後は全件同点。追加学習後は4,096件中4,086件で内部側を選びました。</small></div>
<div class="box"><b>完全に対称な条件</b><div class="big">49.32%</div><small>過去の記録が両側から消えると、予定変更は0件でも識別は偶然の水準でした。</small></div></div>
<div class="insight"><strong>古い行動をやめることと、代わりの方法を見つけることは分けて観測できました。</strong> 新しい方法が役立つには、片側だけに残る情報と、それを比較できる表現が必要でした。</div></section>
<section><div class="tag">02　/　見つかった方法</div><h2>1回目に動かした記録を、2回目で読み直す。</h2>
<p>内部側と世界側に、8桁の記録を入れる場所が8個ずつあります。学習器は番号だけが付いた操作を二つ選べます。各操作は一つの場所を読み、別の場所と中身を交換します。番号から接続先は分かりません。読み取った値には毎回異なる桁の反転が加わります。</p>
<p>配線0では操作0で場所5の記録を場所7へ移し、次の操作5で場所7を読みました。二つの指令と二つの応答を使い、反転の影響を取り除いて同じ記録が残っているかを確かめる規則が、全8配線で現れました。</p>
<div class="twins">__EXAMPLE__</div>
<small>配線0・試行1の実測値。学習後の規則に沿って反転を取り除いた値を表示しました。側Aが内部です。緑は一致した桁、橙は異なる桁です。</small>
<details><summary>4つの値をどう組み合わせたか</summary><p>1回目の指令と応答を P₁、Y₁、2回目を P₂、Y₂ とすると、1桁ごとに次の条件が成立するかを調べる真理値表になりました。</p><div class="eq">P₁ ⊕ Y₁ ＝ P₂ ⊕ Y₂</div><p>⊕ は2値が違うとき1を返す排他的論理和です。左右のうち、この条件を満たす桁が多い側を選びます。位置の対応も正しい式も探索器には渡していません。4入力までの任意の真理値表を試せるようにしたのは実験者です。</p><p>内部側では全8桁が一致します。外部側は新しい無作為の8桁を読むため、全桁が偶然一致する確率は1/256です。同点を公平に処理すると、この装置での理論上の識別率は511/512、約99.80%です。</p></details></section>
<section><div class="tag">03　/　因果関係の検査</div><h2>記録が残る場所を入れ替えたら？</h2>
<div class="stage"><div class="pills" id="options"><button data-j="0" aria-pressed="true">自分だけ保持</button><button data-j="1" aria-pressed="false">両方とも保持</button><button data-j="2" aria-pressed="false">世界だけ保持</button></div>
<div id="output" aria-live="polite">自分側を選んだのは4,086件（99.76%）</div>
<div class="bar"><span>自分を選択</span><div class="track"><div class="fill" id="inner" style="width:99.76%"></div></div><b id="ip">99.76%</b></div>
<div class="bar"><span>世界を選択</span><div class="track"><div class="fill" id="outer" style="width:0.24%"></div></div><b id="op">0.24%</b></div>
</div><p><strong>記録が残る側だけを逆にすると、自分側を選んだのは6件でした。</strong> 同じ規則が、今度は世界側をほぼ必ず選びます。学習器が使ったのは記録の連続性です。自分を環境によらず同定できるとまでは言えません。</p>
<div class="wide"><table><thead><tr><th>学習後の操作</th><th>予定変更率</th><th>自分側の選択数</th><th>識別率</th><th>平均総損失</th></tr></thead><tbody>__CONTROL__</tbody></table></div>
<p class="note">各4,096件。操作を無効にしても費用は同じです。二つのうち片方を外すと識別が崩れました。以前の出力に戻しても識別は変わらず、目先の失敗だけが増えました。</p></section>
<section><div class="tag">04　/　学習の経過</div><h2>新しい方法を見つけるのと、古い方法が消えるのはどちらが先か。</h2>
<div class="stage"><div class="legend"><span style="color:#057166">● 自分側の識別率</span><span style="color:#a85815">● 予定を変えた割合</span></div>__PLOT__<small>環境が変わった時点を基準に、8方針の結果を重ねました。更新1回につき1方針で34,816試行を使用します。各点の採点には同じ4,096件を使い、成績は学習に戻していません。</small></div>
<p>主条件で新しい規則が出たのは、切り替え後1回目の更新で5方針、2回目で2方針、3回目で1方針でした。以前の出力変更は全方針で4回目に消えました。</p>
<p>ただし、出力表は最短でも4か所の書き換えが必要で、主条件では1回に1か所しか編集できません。複数箇所を同時に変えられる追試では、1回目で8方針中7方針が旧行動を止め、そのうち2方針はまだ新しい方法を見つけていませんでした。<strong>新旧の順番は更新方法に依存します。</strong></p></section>
<section><div class="tag">05　/　判定と限界</div><h2>やめることだけに成功した条件もありました。</h2>
<div class="wide"><table><thead><tr><th>条件</th><th>予定変更率</th><th>自分側の選択数</th><th>識別率</th><th>平均総損失</th></tr></thead><tbody>__MAIN__</tbody></table></div>
<p class="note">各4,096件。平均総損失は4課題の失敗数と、追加操作1回につき2点の合計です。新しい評価標本でも、主条件は4,096件中4,093件（99.93%）で自分側を選びました。</p>
<p>3入力までの条件では、予定を変えたのは142件に減りましたが、識別率は50.15%でした。二つの指令と二つの応答のうち一つを伏せると、今回のランダムな反転の下では、残りの値から左右の向きを決められません。この限界は今回の装置と、桁ごとに一つの表を使う方式に限られます。</p>
<ol><li>前回の8方針をそのまま開始点にし、直前まで両者が同じ反応をした場面を評価しました。切り替えの時期は方針ごとにずらし、通知しませんでした。採点上の自分は外界を通る前の出力経路を決める側です。</li>
<li>実験者が新しく用意したのは、匿名の二つの操作を試せる装置、片側だけ記録が残る条件、出力表と判定規則を継続的に探索する仕組みです。装置と探索は切り替え前から使えます。前回のプログラムが独力で装置を設計したわけではありません。</li>
<li>採点に使うのは失敗数と操作費用の合計です。正解の側、変更時期、操作の組み合わせ、判定式を渡していません。識別の成否そのものにも点は与えていません。</li>
<li>探索は成績が落ちる前から動き続けます。行動の置き換えは確認できますが、自分の限界を自覚して探索を始めたという主張は、この設計では検証できません。</li></ol>
</section><footer class="note">2026-12-29　｜　<a href="https://github.com/boijaaa/Aion-Kairos/blob/6c34758f5102cf9b5257c1fe8448e120f89b98a3/v0.6/questions/bits.py">Aion-Kairos</a>　×　<a href="https://github.com/boijaaa/Epistemic-Exoskeleton/blob/0bc09502c77306a851601a8e7f6b88be2742b0b1/experiments/v03_operator_synthesis/engine.py">Epistemic-Exoskeleton</a><br>再現用の一式には、方針の更新履歴、未使用データでの判定、対照条件、独立検算器を収録しました。</footer></main>
<script>
const counts=[4086,2051,6], buttons=Array.from(document.querySelectorAll('[data-j]')),get=id=>document.getElementById(id);
function show(i){
 const v=counts[i],a=(v/4096*100).toFixed(2)+'%',b=((4096-v)/4096*100).toFixed(2)+'%';
 get('inner').style.width=a;get('outer').style.width=b;
 get('ip').textContent=a;get('op').textContent=b;
 get('output').textContent='自分側を選んだのは'+v.toLocaleString('ja-JP')+'件（'+a+'）';
 buttons.forEach((btn,j)=>btn.setAttribute('aria-pressed',String(i===j)));
}
buttons.forEach((button,i)=>button.onclick=()=>show(i));show(0);
</script></body></html>"""
body=body.replace('__CSS__',(ROOT/'report.css').read_text()).replace('__EXAMPLE__',example()).replace('__MAIN__',main).replace('__CONTROL__',control).replace('__PLOT__',graph())
(ROOT/'Aion-Epistemic-Replacement.html').write_bytes(body.encode())
