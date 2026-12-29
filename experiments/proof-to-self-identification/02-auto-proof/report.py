"""Render the result and the finite lower-bound witnesses after the experiment."""
from pathlib import Path
from html import escape
import json,re
from collections import Counter
from certificate import prove
from verify import check
OUT='Aion-Epistemic-AutoProof.html'
def render(root):
    folder=root/'results'
    def read(n):return json.loads((folder/n).read_text(encoding='utf8'))
    data=read('traces.json')
    main=read('main.json')
    check(main==data['main'],'trace')
    _,stats=prove(main,read('linear.json'))
    dist=read('distance.json')
    actions=main['records']
    def events(a):return [r for r in actions if r['action']==a]
    first,last=events('open')
    ce=events('universal_check')[0]['witness']
    old,new=events('consensus')
    bits=len(main['evidence'])
    labels=['e ≥ j','e ≤ −j','x − k ≥ j','x − k ≤ −j','m − k ≥ j','m − k ≤ −j','z − k ≥ j','z − k ≤ −j']
    obs={r['code']:r for r in main['observations']}
    def fmt(q):
        v=obs[q]
        return str(q)+'　'+str(tuple(v['h'])).replace(' ','')+'　'+str(v['k'])+','+str(v['j'])
    def tab(header,rows):
        head=''.join('<th>'+escape(str(x))+'</th>' for x in header)
        body=''.join('<tr>'+''.join('<td>'+escape(str(x))+'</td>' for x in row)+'</tr>' for row in rows)
        return f'<div class="scroll"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'
    proofpairs=tab(['必須の比較','真の例　番号・個数・k,j','偽の例　番号・個数・k,j'],
        [(labels[int(i)],fmt(p),fmt(q)) for i,(p,q) in main['evidence'].items()])
    expression=re.sub(r'x(\d+)',lambda t:'['+labels[int(t[1])]+']',new['expression']).replace('|',' ∨ ').replace('&',' ∧ ')
    log=tab(['操作','入力番号','答え','残る候補','必須入力数'],
       [('候補を分割' if r['action']=='split' else ('反例を追加' if r['action']=='counterexample' else '隣の入力を質問'),
         r['code'],r['bit'],f"{r['after']:,}",r['essential']) for r in actions if 'essential' in r])
    intro=tab(['対象','初期上限','探索した上限','証明した最小値'],
       [(name,data[key]['start'],' → '.join(map(str,data[key]['levels'])),data[key]['lower']) for key,name in
       [('main','任意の距離'),('longest','最大の距離'),('low','3k ≤ s'),('mixed','3k ≤ s かつ x ≤ k'),('any_start1','任意の距離、上限1から開始')]])
    perms=[r for t,r in data.items() if t.startswith('perm_')]
    pgood=sum(v['checked']=='minimal' for v in perms)
    physical=sum(v['matrices']*v['masks'] for v in dist['physical'])
    col=next(e for e in data['missing_input']['records'] if e['action']=='collision')
    left,right=col['first'],col['second']
    changes=tab(['初期の質問範囲','範囲を固定','自動拡張で使った範囲','証明した最小値'],
      [(f'幅3〜{w}' if w>3 else '幅3','保留' if data[f'frozen_{w}']['checked']=='no_claim' else '証明成功',
        '幅3〜'+str(data[f'widen_{w}']['width_end']),data[f'widen_{w}']['lower']) for w in range(3,10)])
    return f"""<!doctype html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>4演算の限界を自分で検出できるか｜Aion × Epistemic</title>
<style>
*{{box-sizing:border-box}} body{{margin:0;color:#142c38;background:#fbfbf8;font:16px/1.85 system-ui,"Yu Gothic",sans-serif;font-variant-numeric:tabular-nums}}
header{{background:#152e3b;color:#fff;padding:40px 0 34px;border-top:6px solid #30bda0}}
main,.wrap{{max-width:875px;margin:auto;padding:0 30px}}header p{{color:#d7e8ef;max-width:710px}}
h1,h2{{font-family:"Yu Mincho","Noto Serif CJK JP",serif;line-height:1.48;letter-spacing:-.02em;margin:12px 0}}
h1{{font-size:clamp(26px,4vw,42px)}}h2{{font-size:clamp(22px,3.4vw,29px)}}h3{{font-size:18px;margin:22px 0 4px}}p{{margin:8px 0 13px}}
b,strong,a,summary{{color:#006859}}.tag,.num{{font-weight:700;font-size:12px;letter-spacing:.12em}}.tag{{color:#8de4cf}}.num{{color:#007564}}
.metric{{display:grid;grid-template-columns:repeat(3,1fr);border-bottom:1px solid #bececf;margin:0;padding:22px 0;text-align:center;gap:7px}}.metric strong{{display:block;font-size:clamp(25px,4.3vw,36px);line-height:1.4}}.metric div{{font-size:14px}}
section{{padding:32px 0;border-bottom:1px solid #cbd9d9}}.scroll{{overflow-x:auto;margin:15px 0}}table{{border-collapse:collapse;width:100%;font-size:14px;text-align:right;white-space:nowrap}}
th,td{{padding:8px 10px;border-bottom:1px solid #d8e1e1}}th:first-child,td:first-child{{text-align:left}}th{{background:#e1eeeb}}tr:nth-child(even){{background:#f3f6f5}}
.box,.math{{background:#eaf5f1;border-left:4px solid #00846f;margin:16px 0;padding:14px 18px}}.math{{font-family:Cambria,"Times New Roman",serif;font-size:19px;overflow-wrap:anywhere}}.sub,footer{{font-size:14px;color:#47616e}}.warn{{color:#933718}}summary{{font-weight:700;cursor:pointer}}details{{padding:10px 0}}code{{overflow-wrap:anywhere}}footer{{padding:24px 0 40px}}a{{text-underline-offset:3px}}ol{{padding-left:1.4em}}li{{margin:7px 0}}
@media(max-width:600px){{main,.wrap{{padding:0 16px}}body{{font-size:15px}}header{{padding:28px 0 24px}}section{{padding:24px 0}}td,th{{font-size:13px;padding:7px}}.metric div{{font-size:12px}}.math{{font-size:17px}}}}
@media print{{header{{background:white;color:#152e3b;padding:12px 0}}header p,.tag{{color:inherit}}body{{font-size:10.5pt}}.scroll{{overflow:visible}}table{{break-inside:avoid;font-size:10pt}}h2,h3{{break-after:avoid}}section{{padding:14px 0}}}}
</style></head><body><header><div class="wrap"><div class="tag">AION–KAIROS　×　EPISTEMIC EXOSKELETON</div>
<h1>4演算の限界を自分で検出できるか</h1>
<p>プログラムは全員一致した候補を反例で退け、必須の入力数から探索上限を更新しました。最後に、選んだ式がすべての幅で正しく、これ以上短くできないことを検証しました。</p></div></header>
<main><div class="metric"><div><strong>{old['left']} → 0</strong>反例で残った候補</div><div><strong>{first['limit']} → {last['limit']}</strong>探索上限の変更</div><div><strong>{new['gates']} 演算</strong>証明した最小値</div></div>
<section><span class="num">01　実験の範囲</span><h2>何を与え、何を任せたか</h2>
<p>3本のビット列を1回に1マスずつ反転し、3組のハミング距離をすべて指定値 2k にそろえます。k は1以上、幅 n の3分の1以下の整数です。3行を使える場合の最短手数を D、使える2行を最も有利に選んだ場合を C とします。任意の正整数 j について <b>「C − D ≥ j か」</b>を答える最短の論理式を探します。</p>
<p>前回、4演算で失敗したのは距離を指定する場合でした。今回も同じ8比較を使い、2入力の AND と OR をそれぞれ1演算と数えます。比較や並べ替え自体の費用は含みません。</p>
<div class="box"><b>設計として与えたもの</b>　問題の定義、8比較、初期上限、候補を分ける質問、全員一致後の検査、必須の入力を探す方法、演算数の下限を数える規則、最短距離と不等式の証明方法。<br>
<b>実行中に決めたもの</b>　調べる入力、反例、必須な比較、上限を変えるかどうかと次の値、採用する式、各証明に使う具体的な証拠。</div>
<p class="sub">前回の答えは設計者に既知です。探索器は前回のログ、最終式、次の上限、正解の入力番号を読み込みません。今回追加した制御と検証の手続きはあらかじめ実装しました。</p></section>
<section><span class="num">02　実行ログ</span><h2>全員一致を崩したのは幅4の反例</h2>
<ol><li><b>候補を絞る。</b> {first['total']:,}関数に対して{len(events('split'))}問。残った{old['left']}候補は質問集合上で予測が一致しました。</li>
<li><b>等価性を検査する。</b> 先頭の候補に反例が存在することを整数式で確認し、小さな実例を探索しました。A＝0000、B＝0000、C＝1111、目標距離2の場合、実際の最短手数は D＝{ce['D']}、C＝{ce['C']}。全候補が「1手以上は増えない」と予測したため、候補は0個になりました。</li>
<li><b>原因を調べる。</b> 既知の入力から比較結果を1つだけ変える質問を{len(events('neighbor'))}問追加。答えが反転する組が、異なる{bits}種類の比較に見つかりました。{bits}入力を結ぶには少なくとも{bits-1}演算が要るので、上限を{last['limit']}に設定しました。</li>
<li><b>証拠を引き継ぐ。</b> 既得の{last['retained']}件を再利用し、{last['total']:,}関数から{last['after']}候補へ。先頭の式を選び、幅の制限なしで検証しました。</li></ol>
<details><summary>入力ごとの経過を開く</summary>{log}<p class="sub">入力番号は8比較を下位ビットから並べた十進値です。1は真、0は偽。探索器に入ったのは{len(obs)}件です。反例の具体化には別途{main['diagnostic_reads']}回の照合があり、幅優先探索の結果参照は計{main['bfs_lookups']}回でした。証明工程の計算量は別です。</p></details>
<p><b class="warn">全員一致で停止する対照</b>では、同じ質問を経て誤った{old['gates']}演算の式を採用しました。実行後の検査で反例が見つかりました。</p></section>
<section><span class="num">03　証明</span><h2>{new['gates']}演算で十分であり、{new['gates']-1}演算では足りない</h2>
<p>各列を全員一致、Aだけ違う、Bだけ違う、Cだけ違うの4種類に分類し、個数を (u,a,b,c) とします。s＝a＋b＋c、e＝3k−s とし、a,b,c を小さい順に x ≤ m ≤ z と並べます。8比較は e, x−k, m−k, z−k の各値が j 以上か、−j 以下かを順に判定したものです。</p>
<h3>探索が選んだ式</h3><div class="math">{escape(expression)}</div>
<p class="sub">∨ は「または」、∧ は「かつ」。角括弧は1つの比較を表します。次の下限証明と上限証明は、今回の入力表現のもとで成立します。</p>
<h3>下限の証明</h3><p>次の各行は、左に示した比較の値だけが異なり、正答が逆になる2つの実例です。必要な比較を一つでも読まない式は、対応する2例を区別できません。</p>
{proofpairs}
<p class="sub">各例は入力番号、(u,a,b,c)、k,j の順です。個数そのものが複数変わっても、8比較の結果は1ビットしか変わりません。各正答は反転グラフの幅優先探索で再計算しました。</p>
<p>{bits}種類の入力をすべて使う必要があります。2入力演算を g 個使う式の木には葉が g＋1 枚あるため、g ≥ {bits}−1 ＝ {bits-1} です。</p>
<h3>上限の証明</h3>
<p>1.　1列の8通りについて、同じ型ならどの行を反転したときも移動先の型が一致します。3辺は a＋b、b＋c、c＋a です。距離 2k の目標は (n−3k,k,k,k) です。個数のグラフ上の経路を、実際の列を選んでそのまま実現できます。</p>
<p>2.　各行制限で許される型の移動を列挙します。隣接する型で値の差が1以下になる整数の重み p を生成し、現在の個数 h と目標 g について p·(h−g) の最大値 F を候補にしました。すべての非負整数の個数で、F は非負、目標でのみ0、どの1手でも高々1しか減らず、目標以外では必ず1減らせる手があります。これを4通りの移動グラフで Z3 により検査しました。したがって F 回未満では着けず、1ずつ減らせば F 回で着きます。</p>
<p>3.　各制限で得た F を用い、上の式と C−D ≥ j が異なる入力を整数の全範囲で探索しました。反例は存在しません。さらに、次の独立した計算で、F から比較式までの含意を両方向とも証明しました。</p>
<p>4.　4つの値を j で割り、それぞれ −1 以下、−1 と1の間、1以上の3つに区分します。{stats['regions']}通りのうち{stats['empty_regions']}通りは矛盾します。残りで最大値の候補を場合分けし、予測が真なら偽の条件を、偽なら真の条件を仮定しました。各枝で不等式を正の整数倍して足し、変数がすべて消えて矛盾する計{stats['contradictions']}件の記録を生成しました。検算では記録の整数係数を代入し、すべての枝が閉じることを確認しました。</p>
<p><strong>正しい{new['gates']}演算の式が見つかり、下限に達したので、最小値は{new['gates']}です。□</strong></p>
<p class="sub">整数の加算による検算は、最短距離の式を得た後の段階を対象とします。距離式の正しさは前段の検査と帰納法によります。定理証明支援系で全手続きを形式化したものではありません。</p></section>
<section><span class="num">04　対照実験</span><h2>失敗のたびに1演算足していないか</h2>
{intro}
<p>目標距離を可能な最大値に限る場合は、4演算で終了しました。別の制限では最小2演算、1演算も認定しました。初期上限を1に落とした主問題では、必須入力の証拠がそろって1から5へ直接移りました。</p>
<p>4条件それぞれで入力の並びを24通りに変えました。{len(perms)}回中{pgood}回で正しさと最小性を検証できました。同じ課題の並べ替えなので、異なる数学問題への転用率を示す数字ではありません。</p>
<h3>入力を欠いたらどうなるか</h3>
<p>「x−k ≥ j」の比較を常に偽にしました。個数 {tuple(left['h'])} と {tuple(right['h'])} で k＝j＝1 のとき、見える入力は同じ番号{left['code']}ですが、正解は{left['bit']}と{right['bit']}です。同じ入力に異なる答えを返すことはできないので、演算を増やさず停止しました。</p>
<h3>調べられる例が少なかったらどうなるか</h3>
{changes}
<p>質問できる入力の幅を固定した条件では、幅3、4、5から始めた3回で、4演算の候補は消えても次の上限を根拠づけられず、結論を保留しました。失敗を見た後に質問範囲を1桁ずつ広げる仕組みを追加して再実行すると、いずれも幅6まで広げた時点で証明できました。この追加規則は設計側の介入です。</p>
<p class="sub">幅の制限は能動的に質問する例だけにかかります。反例検査は始めから全幅で行い、質問範囲外の例も返します。実際に幅8までの試行で、幅9の反例を取り込んでいます。</p>
</section>
<section><span class="num">05　再現性と限界</span><h2>自動でできたのはどこまでか</h2>
<p>開始後に人が次の入力、演算上限、最終式を指示することなく、反例発見から最小性の証明まで進みました。制御規則には、証拠が不足したら保留する分岐も含めました。実行は決定的な Python コードと Z3 を使用し、外部モデルへの問い合わせはありません。</p>
<p>幅3〜5の実際の3行のビット列に対し、4通りの行制限で延べ{physical:,}条件を直接検算しました。別の検査プログラムは探索をやり直さずに、観測時点での数え上げ、式の正しさ、最小性を再検査します。証明の枝の削除、重みの破損、必須入力の証拠の削除、根拠のない上限変更、論理演算の差し替えを行った5例は、すべて棄却されました。</p>
<p>探索器が必須入力の数え方や証明の戦略そのものを発明したわけではありません。今回試したのは、既知の問題と用意した表現の中で、<b>どこが不足しているかを自分で判定し、必要な変更量と証明の中身を具体化できるか</b>です。</p>
</section>
<footer>使用したコード　<a href="https://github.com/boijaaa/Aion-Kairos/blob/6c34758f5102cf9b5257c1fe8448e120f89b98a3/v0.6/questions/bits.py">Aion-Kairos の質問選択</a> ／ <a href="https://github.com/boijaaa/Epistemic-Exoskeleton/blob/0bc09502c77306a851601a8e7f6b88be2742b0b1/experiments/v03_operator_synthesis/engine.py">Epistemic-Exoskeleton の候補列挙と失敗検出</a><br>再現用一式の results/main.json が主実験、results/linear.json が不等式の証明記録、results/scores.csv が対照を含む全実行の集計です。</footer>
</main></body></html>"""
if __name__=='__main__':
    root=Path(__file__).resolve().parent
    (root/OUT).write_bytes(render(root).encode('utf8'))
