"""Generate the offline Japanese report and a small interactive reconstruction."""
from pathlib import Path
import csv,json
from verify import history,measure
ROOT=Path(__file__).resolve().parent
D=ROOT/'results'
def read(p):
    with p.open(encoding='utf8') as f:return list(csv.DictReader(f))
plan=json.loads((D/'plans'/'0.json').read_text())
cases=read(D/'cases.csv')
traces=read(ROOT/'previous'/'traces.csv')
demos=[]
for i in [100,6,43]:
    r=traces[i];initial,target,ds=history(r)
    mask=int(cases[2*i]['mask'])
    def make_step(q):
        t,u=plan['times'][q['u']]
        op,side,j,b=plan['layout'][0][q['a']]
        return dict(a=q['a'],m=q['m'],side=side,k=j,b=b,t=t,u=u,code=q['vote'],
               plain=[4*(((initial^target^ds[x])>>j)&1) for x in [t,u]],
               vals=[measure(plan['layout'],q,[t,u],initial,target,ds,mask,s) for s in (0,1)])
    demos.append(dict(case=i,loss=list(map(int,r['costs'].split())),
            steps=[make_step(q) for q in plan['steps']],stop=[int(cases[2*i+s]['calls']) for s in (0,1)],
            out=[int(cases[2*i+s]['pred']) for s in (0,1)]))
summ=read(D/'summary.csv')
s={r['condition']:r for r in summ if r['split']=='test'}
extra=read(D/'extended.csv')
caps=[1,2,4,8,16,24,32,48,64]
c=[r for r in read(D/'curve.csv') if int(r['cap']) in caps]
def fmt(v):return f'{int(v):,}'
def line(name,r):
    return '<tr><td>'+name+'</td>'+''.join('<td>'+fmt(r[x])+'</td>' for x in ['correct','wrong','hold'])+'<td>'+f"{int(r['correct'])/int(r['n'])*100:.2f}%"+'</td></tr>'
rows=''.join(line(label,s[k]) for label,k in [('時点を選択','main'),('始点と終点を指定','end'),('学習時に時点を混合','mixed'),('介入を無効化','off'),('固定を反転に変更','toggle'),('操作番号を再配置','buttons'),('計器番号を再配置','meters'),('読取誤り 1%','noise_1pct')])
rows+=line('保留後も続行 *',next(r for r in extra if r['split']=='test' and r['cap']=='384'))
html="""<!doctype html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>変わったのは自分か、世界か｜介入の発見</title>
<style>
*{box-sizing:border-box}html{color-scheme:light}body{margin:0;color:#173445;background:#f5f5f0;font:16px/1.85 system-ui,"Yu Gothic",Meiryo,sans-serif;letter-spacing:.015em}main,.inner{max-width:960px;padding:0 30px;margin:auto}
header{background:#112f3d;color:#fbfcf7;padding:56px 0 42px}header p{color:#deede9;max-width:760px;margin-bottom:0}
h1,h2,h3{line-height:1.45;letter-spacing:.01em;margin:0;text-wrap:balance}h1{font-size:clamp(1.95rem,5vw,3.15rem);margin-top:20px}h2{font-size:clamp(1.35rem,3vw,1.85rem);margin:5px 0 16px}h3{font-size:1.12rem}p{margin:12px 0 16px}
.tag{font:bold .75rem/1.65 ui-monospace,monospace;letter-spacing:.1em;color:#0d7268}header .tag{color:#81d9c7}section{margin:42px 0 0;padding-bottom:34px;border-bottom:1px solid #c9d7d5}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:20px 0}.box,.stage,.pair{padding:20px;background:#fff;border:1px solid #d5dfdc;border-radius:13px}
.big{font:bold clamp(1.95rem,4vw,2.65rem)/1.35 system-ui;font-variant-numeric:tabular-nums;color:#096559;margin:5px 0}.big span{font-size:1rem;color:#587080}small,.note{display:block;color:#506572;font-size:.865rem;line-height:1.8}
.insight{padding:16px 19px;background:#e5f1ec;border-left:4px solid #108575;border-radius:0 10px 10px 0;margin:20px 0 0}strong{color:#075f55}
button,select{font:inherit;font-size:.9rem;line-height:1.5;background:#fff;color:#173445;border:1px solid #abbdbd;border-radius:8px;min-height:40px;padding:7px 12px;cursor:pointer}button.active,button[aria-pressed=true]{background:#155265;border-color:#155265;color:white}button:hover{border-color:#157468}button:focus-visible,select:focus-visible{outline:3px solid #e08c31;outline-offset:2px}
.pills{display:flex;flex-wrap:wrap;gap:7px;margin:12px 0}.twins{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:10px 0}.pair{padding:14px 16px;background:#f4f7f7;border:0;border-top:4px solid #2e628b}.pair:nth-child(2){border-color:#d28432}
.read{font:bold 2rem/1.6 ui-monospace,monospace;letter-spacing:.06em}.info{font-size:.94rem;margin:10px 0}.stage{padding:20px 24px}.hot{background:#e0f3eb;color:#046256}.step{display:flex;align-items:center;flex-wrap:wrap;gap:7px}label{font-size:.89rem}.wide{overflow-x:auto}
table{width:100%;font-variant-numeric:tabular-nums;border-collapse:collapse;white-space:nowrap;font-size:.93rem}th,td{border-bottom:1px solid #d4dddb;padding:9px 12px;text-align:right}td:first-child,th:first-child{text-align:left}th{background:#e6ecea;color:#284456}tbody tr:last-child{background:#e3f1e9}td:first-child{font-weight:600}
.bar{display:grid;grid-template-columns:128px 1fr 72px;gap:10px;align-items:center;font-size:.89rem;margin:12px 0;font-variant-numeric:tabular-nums}.bar b{text-align:right}.track{height:15px;background:#e5eae8;border-radius:5px;overflow:hidden}.fill{height:100%;background:#117766}.bar:last-child .fill{background:#9e7040}
details{margin:15px 0}summary{cursor:pointer;font-weight:bold;color:#134d59}code{background:#e8eeeb;padding:.1em .25em;font-size:.9em}a{color:#08675c}footer{padding:26px 0 42px}ol{padding-left:1.5em}li{margin:8px 0}
@media(max-width:640px){main,.inner{padding:0 16px}header{padding:35px 0 27px}.grid{grid-template-columns:1fr;gap:8px}.box{padding:12px 16px}.big{font-size:1.9rem}section{margin-top:30px;padding-bottom:25px}.bar{grid-template-columns:96px 1fr 55px;gap:6px;font-size:.8rem}.stage{padding:13px}.pair{padding:12px 9px}.twins{gap:6px}.read{font-size:1.65rem}th,td{font-size:.84rem;padding:8px}button{padding:7px 10px}.info{font-size:.88rem}}
@media print{section,.box,.stage,.pair{break-inside:avoid}body{background:white;font-size:10pt}header{background:white;color:#173445;padding:1em 0}header p,header .tag{color:#173445}button,select,.pills{display:none}section{margin-top:16px;padding-bottom:12px}details>*{display:block}main,.inner{max-width:none}}
</style></head><body>
<header><div class="inner"><div class="tag">AION–KAIROS　×　EPISTEMIC–EXOSKELETON　 /　05</div>
<h1>変わったのは自分か、世界か。</h1>
<p>同じ失敗履歴から出発した二つの系を、どこに手を加え、いつ、何を測れば見分けられるか。学習器には、操作の意味も、変化の原因も知らせずに試しました。</p>
</div></header><main>
<section><div class="tag">01　/　結果</div><h2>見分け方を学べました。命名には手がかりが要りました。</h2>
<div class="grid">
<div class="box"><b>発見した組み合わせ</b><div class="big">16<span> / 384 通り</span></div><small>有効な16通りを、8種類すべての配線で回収。選択時の正解ラベルはゼロ。</small></div>
<div class="box"><b>二つを異なる記号で判定</b><div class="big">3,974<span> / 4,096 組</span></div><small>両方とも保留せず異なる答えを出した組数。名前の割り当ては不要です。</small></div>
<div class="box"><b>配線ごとに一例で命名後</b><div class="big">8,046<span> / 8,192 件</span></div><small>正答率98.22%。誤判定0件、保留146件。平均4.77回の比較で停止しました。</small></div>
</div>
<p>最もよく効いた手順には共通点がありました。<strong>二つの時点の複製で、同じ場所を同じ値に固定し、対応する問題群の失敗数を比べる</strong>というものです。自分側を固定しても差が出れば、変化が残っているのは世界側です。世界側を固定して差が出れば、自分側が変わりました。差が出ないときは、別の場所や時点を調べます。</p>
<div class="insight">片方を止めると、もう片方の変化だけが見えます。二つの側の区別は観測から得られましたが、どちらを「自分」と呼ぶかは、記録だけでは一意に決まりません。</div>
</section>
<section><div class="tag">02　/　実際の試行を再生</div><h2>最初も最後も12問失敗。それでも途中に差がありました。</h2>
<p>配線0の試行100では、48手後に成績に関わる全8か所が元に戻りました。第4手と第45手の複製で世界側の一か所を固定すると、自分が変わった系だけで計器の値が変わります。</p>
<div class="stage">
<div class="pills" id="sample"><button class="active" data-idx="0">元に戻った例</button><button data-idx="1">失敗場所が交替</button><button data-idx="2">保留した例</button></div>
<div id="desc" class="info">試行100　総失敗数 12 → 12</div>
<div class="step"><label for="pick">比べる手順</label><select id="pick"><option>6回目</option></select><button id="on" aria-pressed="true">介入あり</button><button id="off" aria-pressed="false">介入なし</button></div>
<div id="explain" class="info">操作41で世界側の位置5を1に固定し、計器2を読みます。比較順は第45手、第4手です。</div>
<div class="twins"><div class="pair hot" id="card0"><b>自分が変化</b><div class="read" id="v0">0 → 4</div><small id="s0">差が出ました</small></div><div class="pair" id="card1"><b>世界が変化</b><div class="read" id="v1">4 → 4</div><small id="s1">差が出ません</small></div></div>
<small id="out">実際の停止は自分側で6回、世界側で7回です。</small>
</div><p class="note">二つを横に並べたのは結果の説明用です。学習器は一度に一方の記録だけを受け取ります。各欄は8問のうちの失敗数で、矢印は選んだ二時点の比較順を表します。実際の停止後の操作も、検算用に試せます。</p>
</section>
<section><div class="tag">03　/　観測予算</div><h2>4回までで、5,124件を判定</h2>
<p>同じ回数だけ手を加えても、操作と計器の対応を知らずに選ぶと、差が見えることはまれでした。各比較には、別時点の複製を二つ使います。</p>
<div class="stage"><div id="caps" class="pills"></div>
<div id="budget">上限4回で正しく判定した割合。保留を含む全8,192件が分母です。</div>
<div id="bars"><div class="bar"><span>時点も選択</span><div class="track"><div class="fill" style="width:62.55%"></div></div><b>62.55%</b></div>
<div class="bar"><span>始点と終点</span><div class="track"><div class="fill" style="width:68.81%"></div></div><b>68.81%</b></div>
<div class="bar"><span>無作為</span><div class="track"><div class="fill" style="width:3.08%"></div></div><b>3.08%</b></div></div></div>
<p class="note">無作為条件では、同じ24組の時点と384通りの中から重複なしで抽出します。有効な組で差が出たときは正しい読み方まで与えました。上限4回では252件に成功しました。探索時には配線ごとに1,024本の学習履歴を使い、24 × 384通りを全て評価しました。少ない回数で済んだのは学習後の診断です。</p>
</section>
<section><div class="tag">04　/　比較実験</div><h2>何が欠けると、判定が崩れるか</h2>
<div class="wide"><table><thead><tr><th>条件</th><th>正答</th><th>誤判定</th><th>保留</th><th>正答率</th></tr></thead><tbody>__ROWS__</tbody></table></div>
<p class="note">各行の分母は8,192件です。保留に点は与えていません。介入なしと反転のみでは、両方に同じ応答が返りました。保留を無作為な二択で補う場合、期待正答率はいずれも50%です。</p>
<p><strong>見る時点をそろえる効果。</strong> 学習時に履歴ごとに異なる二時点を抽出し、始点と終点で試すと、正答率は61.19%でした。時点をそろえた比較が効いています。ただし、混合条件は学習時に使った比較数も少なく、時点だけの効果量は確定できません。</p>
<p><strong>始点と終点の強みと限界。</strong> 両時点の総失敗数が同じ266組のうち、221組はどこで失敗したかが変わっていました。局所的に調べるとこの221組を全て識別できました。残る45組は成績に関係する状態が元に戻っており、始点と終点だけでは全て保留でした。時点も選ぶ主条件では、この45組中23組で両方を正しく判定しました。全体では始点と終点を指定した条件のほうが多く判定できました。</p>
<p><strong>* 保留後の追試。</strong> 主条件は学習例を全てカバーした時点でリストを打ち切ります。結果を見た後、実験者が残った候補にも探索を続ける手順を追加しました。16通りと24組の時点の積を上限とし、平均5.13回、最大130回で8,192件全てを判定できました。停止方法の改善を自発的に獲得したとは言えません。</p>
<p>新たに生成した4,096組では主条件が8,042件正答、150件保留、誤判定0件でした。同じ追加手順で全件正答しました。両評価とも配線は学習時と共通です。計器の読みを独立に1%の確率で反転させると310件の誤判定が生じました。</p>
</section>
<section><div class="tag">05　/　命名の限界</div><h2>「自分」という名前は、どこから来たか。</h2>
<p>内部と外部の配線を交換し、どちらが変化したかも反転させると、全ての操作に対して同じ失敗数が返る対照系を作れます。両方に同じ名前を答えれば、必ず片方が外れます。操作を増やしても、この対称性は消えません。</p>
<p>実際、学習器が付けた番号と正しい名前の対応は8配線中2配線で逆向きでした。そこで、探索を終えて計画を固定した後だけ、各配線に「この独立した一例は自分側」と教え、記号の対応を決めました。あらかじめどちらかを自分と決め打ちする根拠はありません。</p>
<details><summary>同じ観測が返る理由を式で見る</summary>
<p>元の初期設定を B、左右に共通の無作為マスクを G、時点 t までの累積反転を Dₜ とします。自分が変化する場合は (Iₜ, Eₜ) = (B ⊕ G ⊕ Dₜ, G)、世界が変化する場合は (B ⊕ G, G ⊕ Dₜ) です。どちらも Iₜ ⊕ Eₜ = B ⊕ Dₜ なので、通常の出力と失敗履歴は一致します。</p>
<p>位置 j の自分側を c に固定すると、局所失敗数は 4 × (c ⊕ Eₜⱼ ⊕ Tⱼ) です。T は同じ試行で固定された課題です。二時点で差が出れば、E のその位置が変化しました。世界側を固定すると、対称に I の変化が分かります。</p>
<p>さらに、G を G ⊕ B に置き換え、変化の原因と全操作の左右の接続を同時に交換すれば、I と E が丸ごと入れ替わります。任意の記号への応答は交換前と同じです。従って過去の応答に合わせて次の操作を選んでも、帰納的に履歴は一致します。第三の基準がないこの条件でのみ、命名を一意に決められないと結論できます。</p></details>
</section>
<section><div class="tag">06　/　実装と範囲</div><h2>実験者が用意したものと、学習器が選んだもの</h2>
<ol>
<li>前回と同じ論理式から64問の判定を構成。8群の各群に、二つの候補を区別できる質問先と、区別できない質問先があります。通常時に同じ失敗履歴を返す二つの原因を用意しました。</li>
<li>実験者は複製、局所の固定・反転、8群の計器、二時点の比較、二群に分類する探索法を用意しました。48個の操作と8個の計器は、配線ごとに番号を無作為に並べ替えました。追加した探索器は前回の行動方針と別のプログラムです。</li>
<li>探索器は他の計器にも現れる共通の変動を探します。個々の読取値のペアをカテゴリとして扱い、重複を除き、異なる計器間の共分散が最も大きい方向を求めます。応答を二分する方法、どの操作と計器を残すか、どの時点を先に試すかを学習しました。全8配線で、選択後に調べると判定に使われた組は (0,4) と (4,0) でした。</li>
<li>正解の履歴、操作対象、配線、原因の名前は探索に渡していません。同じ履歴の両原因を並べるのは評価時だけです。特定の二者択一で、片方だけが変わる設定です。両方が変わる場合や現実の主体の自己認識については検証していません。</li>
</ol>
<p class="note">独立した配線と学習は8回。各回512本の履歴に二つの原因を対応させました。8,192件は独立した8,192回の学習を意味しません。前回の記録を使った探索的な実験です。新規履歴も同じ仕組みと採点規則に従います。</p>
</section>
<footer class="note">2026-12-29　｜　参照実装　
<a href="https://github.com/boijaaa/Aion-Kairos/blob/6c34758f5102cf9b5257c1fe8448e120f89b98a3/v0.6/questions/bits.py">Aion-Kairos</a>　・　
<a href="https://github.com/boijaaa/Epistemic-Exoskeleton/blob/0bc09502c77306a851601a8e7f6b88be2742b0b1/experiments/v03_operator_synthesis/engine.py">Epistemic-Exoskeleton</a>
<br>再現用の一式に全履歴、配線、学習済みの手順、検算器を収録しました。</footer>
</main>
<script>
const demos=__DEMOS__,curves=__CURVES__,limits=__CAPS__;
const get=id=>document.getElementById(id);
let idx=0,active=true;
function display(){
 const ex=demos[idx],q=ex.steps[Number(get('pick').value)];
 get('desc').textContent='配線0 ・ 試行'+ex.case+'　総失敗数 '+ex.loss[0]+' → '+ex.loss[48];
 get('explain').textContent=(active?'操作'+q.a+'で'+(q.side?'世界':'自分')+'側の位置'+q.k+'を'+q.b+'に固定し、':'介入せず、')+'計器'+q.m+'を読みます。比較順は第'+q.t+'手、第'+q.u+'手です。';
 for(let i=0;i<2;i++){
   const v=active?q.vals[i]:q.plain;
   get('v'+i).textContent=v.join(' → ');
   get('card'+i).classList.toggle('hot',active&&v[0]!==v[1]);
   get('s'+i).textContent=active?(v[0]===v[1]?'差が出ません':'差が出ました'):'両方の履歴が一致';
 }
 const st=i=>ex.stop[i]+'回'+(ex.out[i]<0?'で保留':'で判定');
 get('out').textContent='介入ありの実測では、自分側は'+st(0)+'、世界側は'+st(1)+'しました。';
 get('on').setAttribute('aria-pressed',String(active));get('off').setAttribute('aria-pressed',String(!active));
}
function choose(i){
 idx=i;const pick=get('pick');pick.innerHTML='';
 demos[i].steps.forEach((v,k)=>pick.add(new Option((k+1)+'回目 ・ 操作'+v.a+' × 計器'+v.m,k)));
 pick.value=String([5,3,4][i]);active=true;
 document.querySelectorAll('[data-idx]').forEach(b=>b.classList.toggle('active',Number(b.dataset.idx)===i));display();
}
document.querySelectorAll('[data-idx]').forEach(b=>b.onclick=()=>choose(Number(b.dataset.idx)));
get('pick').onchange=display;
get('on').onclick=()=>{active=true;display()};get('off').onclick=()=>{active=false;display()};
function budget(cap){
 get('budget').textContent='上限'+cap+'回で正しく判定した割合。保留を含む全8,192件が分母です。';
 const b=get('bars').children;
 ['main','end','random_oracle'].forEach((kind,i)=>{
 const r=curves.find(z=>z.method===kind&&Number(z.cap)===cap),pct=(100*r.correct/r.n).toFixed(2)+'%';
 b[i].querySelector('b').textContent=pct;b[i].querySelector('.fill').style.width=pct;b[i].title=r.correct+' / '+r.n;
 });
 Array.from(get('caps').children).forEach((b,i)=>b.classList.toggle('active',limits[i]===cap));
}
limits.forEach(v=>{const b=document.createElement('button');b.textContent=v+'回';b.onclick=()=>budget(v);get('caps').append(b)});
choose(0);budget(4);
</script></body></html>"""
html=html.replace('__ROWS__',rows).replace('__DEMOS__',json.dumps(demos,separators=(',',':'))).replace('__CAPS__',json.dumps(caps)).replace('__CURVES__',json.dumps(c))
(ROOT/'Aion-Epistemic-Intervention.html').write_bytes(html.encode('utf8'))
