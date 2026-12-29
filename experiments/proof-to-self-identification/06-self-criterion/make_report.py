"""Rebuild a single-file offline report from the local result tables."""
from pathlib import Path
import csv,json
ROOT=Path(__file__).resolve().parent
D=ROOT/'results'
def read(name):
    with (D/name).open(encoding='utf8') as f:return list(csv.DictReader(f))
r={(a['train'],a['test']):a for a in read('summary.csv') if a['phase']=='20'}
sample=[v for v in read('shadow_cases.csv') if v['rep']=='0' and v['case']=='1' and v['shadow']=='same']
assert len(sample)==2
demo=[[int(row[k]) for k in ['u','script','slip','self_index','choice']] for row in sample]
def row(label,tr,te):
    rec=r[tr,te]
    n=int(rec['picked_self']);d=int(rec['n'])
    return f"<tr><td>{label}</td><td>{n:,}</td><td>{n/d:.2%}</td><td>{int(rec['ties']):,}</td><td>{int(rec['errors'])/d:.2f}</td></tr>"
rows=''.join(row(*v) for v in [
 ('主条件','main','main'),('安定しているのは世界側','main','conflict'),
 ('指令への反応を世界側に移す','main','reverse_drive'),
 ('記録の有用性だけを逆転','main','reverse_pay'),
 ('世界側が有用な状態で再学習','reverse_pay','reverse_pay'),
 ('両側とも指令とは無関係で安定性も同じ','main','no_cues'),
 ('学習時の失敗数をシャッフル','shuffle','main')])
def tape(data):
    a,b,noise,side,selected=data
    vals=[a,b,a^noise]
    assert side==0
    vals=[a,a^noise,b]
    content=''
    for i,(name,v) in enumerate(zip(['指令','側 A','側 B'],vals)):
        content+='<div class="tape"><b>'+name+'</b>'
        for j in range(7,-1,-1):
            cls='' if i==0 else 'yes' if ((a^v)>>j)&1==0 else 'no'
            content+=f'<span class="{cls}">{v>>j&1}</span>'
        content+='<b>'+('一致数' if i==0 else str(8-(v^a).bit_count())+' / 8')+'</b></div>'
    return content
html="""<!doctype html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>どちらを自分と見なすか｜基準の獲得</title>
<style>__CSS__</style></head><body>
<header><div class="inner"><div class="tag">AION–KAIROS　×　EPISTEMIC–EXOSKELETON　 /　06</div>
<h1>どちらを自分と見なすか。</h1>
<p>「これが自分」というお手本を一例も渡さずに、二つの記録のどちらを使うかを学習させました。次の課題での失敗数を頼りに、どんな判断基準が生まれるでしょうか。</p>
</div></header><main>
<section><div class="tag">01　/　結論</div><h2>自分の指令と変化が一致する側を選びました。</h2>
<div class="grid">
<div class="box"><b>自分側を選んだ割合</b><div class="big">98.78%</div><small>4,096件中4,046件。物理的に自分側と定めたのは、外界を通る前の出力を決める側です。</small></div>
<div class="box"><b>指令に従う側を入れ替え</b><div class="big">1.51%</div><small>学習済みの基準を固定し、世界側だけが指令に強く反応するようにすると、自分側の選択は62件でした。</small></div>
<div class="box"><b>命名の見本</b><div class="big">0<span> 件</span></div><small>前回の命名データは読み込んでいません。匿名のグループ分けも再学習しました。</small></div>
</div>
<p>記録を選ぶ規則は学べました。その規則は、どちらの記録が次の課題で役に立つかによって逆転します。物理的な自分を一貫して認識したという証拠は得られませんでした。</p>
<div class="insight"><b>大切な区別</b>　学習器が出した答えは「この記録を使う」です。それを実験者が「自分側を選んだか」で採点しました。学習器自身に「私」という意味が生まれたかは、この行動だけでは分かりません。</div>
</section>
<section><div class="tag">02　/　見つかった規則</div><h2>どの時点を比べるかも、学習で変わりました。</h2>
<p>一方の記録しか見られない次の課題に備えて、最初に匿名の二つの側を調べます。各側で見えるのは8か所の計器の記録と指令などの記号です。各計器の失敗数は0問か4問で、0と1に符号化します。入力列は並べ替え、役割を伏せました。</p>
<div class="eq">第1時点の値 ⊕ 第2時点の値 ＝ 指令</div>
<p>これは学習後に得た規則を読み解いたものです。⊕ は二値が違うとき1、同じとき0を返します。指令が1なら変わり、0なら変わらなかった場所を数えて、8か所のうち一致が多い側を選びました。8回の学習で全て同じ式が得られました。</p>
<div class="wide"><table><thead><tr><th>学習時に変えたこと</th><th>選ばれた基準</th><th>再現数</th></tr></thead><tbody>
<tr><td>主条件</td><td>第1〜2時点の変化が指令と一致</td><td>8 / 8</td></tr>
<tr><td>指令の作用を一つ早める</td><td>第0〜1時点の変化が指令と一致</td><td>8 / 8</td></tr>
<tr><td>安定することだけを有用にする</td><td>第2〜3時点で変化が少ない</td><td>8 / 8</td></tr>
<tr><td>世界側の記録を有用にする</td><td>指令と一致しない場所が多い</td><td>8 / 8</td></tr>
<tr><td>反応と安定性を同時に有用にする</td><td>反応を選択3回、安定性を選択5回</td><td>計8回</td></tr>
</tbody></table></div>
<p>最後の条件では、二つの手がかりが一致する評価で4,036件が自分側を選びました。自分側は指令に反応し、世界側は安定するように分けると1,553件に下がりました。同じ選択結果からでも、どの基準を使っているかは分からないことがあります。</p>
</section>
<section><div class="tag">03　/　追試</div><h2>指令に従って見える外部装置を置くと？</h2>
<p>外部装置には、指令を作るのに使った予定表を先に渡しました。予定通りなら二つの側は全く同じ変化を示します。そこで、予定表を据え置いたまま、実験者が実際の指令だけを差し替えました。</p>
<div class="stage">
<small>配線0 ・ 試行1　学習済みの基準はどちらも同じです。</small>
<div class="pills"><button id="normal" aria-pressed="true">予定通りの指令</button><button id="changed" aria-pressed="false">指令だけ差し替え</button></div>
<div id="tapes">__FIRST__</div><div id="outcome" aria-live="polite">両方とも8か所が一致。差がなく、同点処理で側Bを選びました。</div>
<small>この例ではAが自分側、Bが世界側です。各行は8か所の変化を示し、緑は指令と一致、橙は不一致です。</small>
</div>
<p><strong>予定通りでは4,096件すべて同点</strong>でした。同点時に無作為で選ぶと、自分側は2,010件でした。指令だけを差し替えると4,044件（98.73%）が自分側を選びました。新たな学習や命名の例は使っていません。</p>
<p>別の追試では、外部装置だけが一度も取り違えずに予定表を再現し、自分側には5%の取り違えが残るようにしました。予定通りの指令の下で差が付いた1,327件では、すべて外部装置を選びました。</p>
<p class="note">この追加介入を考えて実行したのは実験者です。学習器が自発的に予定を変えた実験ではありません。主結果を確認後に実施した追試です。</p>
</section>
<section><div class="tag">04　/　対照実験</div><h2>「選ぶ側」と「役に立つ側」を分けてみる</h2>
<div class="wide"><table><thead><tr><th>条件</th><th>自分側</th><th>選択率</th><th>同点</th><th>平均失敗数</th></tr></thead><tbody>__ROWS__</tbody></table></div>
<p class="note">各4,096件。平均失敗数は次の64問に対する値です。各行の学習方針は、再学習・シャッフルと明記した行を除き共通です。同点は公平な乱数で選び、その結果を含めました。主条件の同点74件を保留にすると、自分側4,009件、世界側13件となります。</p>
<p>主条件の平均失敗数は無作為選択の10.56問から5.92問へ減りました。学習を止めたまま世界側だけを有用にすると、選択は同じまま失敗が15.19問に増えます。一方、その環境で学習し直すと世界側を4,046件選び、失敗は5.83問に減りました。</p>
<div class="insight"><strong>何を学んだかを示す反転です。</strong> 指令と連動している側が常に「自分」だという普遍的な判断は得られませんでした。失敗を減らすために、指令との一致を使うことも、その逆を使うことも学べました。</div>
</section>
<section><div class="tag">05　/　前回との接続</div><h2>一例で名前を教える工程を外すとどうなるか</h2>
<p>前回の48手の履歴4,096本について、自分が変わる場合と世界が変わる場合を一つずつ用意しました。完全に左右対称な元の条件では、配線と真因を同時に交換しても全操作の応答が一致します。この対照も同数含めた名前当ては、8,192 / 16,384件で正答率は50%です。</p>
<p>そこで、今回追加した別の短い観測から「次の課題に使う側」を選び、その側を自分と仮置きして、前回の匿名記号に対応させました。同じ履歴の二つの原因には共通の対応を使いました。</p>
<div class="wide"><table><thead><tr><th>判定方法</th><th>正答</th><th>誤判定</th><th>保留</th><th>全件中の正答率</th></tr></thead><tbody>
<tr><td>同点を無作為に決める</td><td>7,947</td><td>99</td><td>146</td><td>97.01%</td></tr>
<tr><td>同点も保留する</td><td>7,873</td><td>26</td><td>293</td><td>96.11%</td></tr>
</tbody></table></div>
<p class="note">ここでの分母は8,192件です。上の98.78%は、別の課題で二つの記録のどちらを選んだかという指標です。新規の4,096件で再評価すると主条件は4,048件（98.83%）でした。</p>
</section>
<section><div class="tag">06　/　設計上の境界</div><h2>選択に意味を持たせた条件</h2>
<ol>
<li>実験者は、外界を通る前に出力先を決める場所を自分側と事前に定義しました。学習器にはこの定義も、どちらが正解かも渡していません。前回からの命名用の一例も使っていません。</li>
<li>主条件では自分側の変化が指令の各桁と95%の確率で一致し、世界側は50%です。一方、別の区間で安定する側は毎回無作為です。次の課題へ直前の更新が持ち越される確率は自分側80%、世界側20%です。この非対称性が学習の手がかりです。</li>
<li>選択後にアクセスできるのは一方の記録だけです。その記録から次の出力を補正し、64問の失敗数だけを成績として受け取ります。選択が「自分」に一致したことへの加点はありません。</li>
<li>各配線で8,192件を使い、二時点の記録から補正する方法を16候補から選びます。次の8,192件では入力8列から最大3列を使う真理値表を探索しました。候補の形式、8か所で一致数を比較する構造、失敗数を減らす目的は実験者が用意しました。</li>
<li>8種類の配線で各512件を評価しました。別の学習器を追加しており、前回のプログラムが自分で目的や仮説の形式を作ったわけではありません。意識の有無や自己概念の成立は検証の対象外です。</li>
</ol>
<details><summary>独立検算と再現性</summary><p>1〜3ゲートの式で学習し、4ゲートの別の式で評価しました。採点規則は共通です。主条件の学習記録から、重複表現を含む14,816個の候補を別の実装で全評価し、全配線で採用式の一致を確認しました。命名例を含まない前回の予測表から再実行し、15ファイルが一致しました。</p></details>
</section>
<footer class="note">2026-12-29　｜　
<a href="https://github.com/boijaaa/Aion-Kairos/blob/6c34758f5102cf9b5257c1fe8448e120f89b98a3/v0.6/questions/bits.py">Aion-Kairos</a>　×　
<a href="https://github.com/boijaaa/Epistemic-Exoskeleton/blob/0bc09502c77306a851601a8e7f6b88be2742b0b1/experiments/v03_operator_synthesis/engine.py">Epistemic-Exoskeleton</a>
<br>同梱の再現用ファイルに、学習時の記録、全判定、対照実験、検算器を収録しました。</footer></main>
<script>
const samples=__DATA__,get=id=>document.getElementById(id);
function show(i){
 get('tapes').innerHTML=samples[i];
 get('normal').setAttribute('aria-pressed',String(i===0));
 get('changed').setAttribute('aria-pressed',String(i===1));
 get('outcome').textContent=i?'Aは8か所、Bは2か所で指令と一致。側Aを選びました。':'両方とも8か所が一致。差がなく、同点処理で側Bを選びました。';
}
get('normal').onclick=()=>show(0);get('changed').onclick=()=>show(1);show(0);
</script></body></html>"""
assert demo==[[129,129,0,0,1],[238,129,0,0,0]]
html=html.replace('__CSS__',(ROOT/'report.css').read_text()).replace('__ROWS__',rows).replace('__FIRST__',tape(demo[0])).replace('__DATA__',json.dumps(list(map(tape,demo)),ensure_ascii=False))
(ROOT/'Aion-Epistemic-Self-Criterion.html').write_bytes(html.encode())
