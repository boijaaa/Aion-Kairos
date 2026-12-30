from analysis import *
def T(head,rows):
    return '<table class="small"><thead><tr>'+''.join('<th scope="col">'+str(x)+'</th>' for x in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in line)+'</tr>' for line in rows)+'</tbody></table>'
def pct(n,d):return f'{100*int(n)/int(d):.2f}%'
def delta(v,k=2):
    v=float(v)
    text=f'{v:+.{k}f}'.replace('-','−') if v else '0'
    color='gain' if v>=0 else 'loss'
    return f'<b class="{color}">{text}</b>'
def pctval(r):return pct(r['right'],r['n8'])
def base(r):return pct(r['solo'],r['n8'])
def diff(r):return delta(r['gain_pp'])
def xv(t):return f'{int(t):,}'
def ask(r):return pct(r['ask'],r['n'])
def plots():
    arr=read('summary'); curves=read('progress');rules=read('rules')
    entry=lambda ctx,mode='learned':next(z for z in arr if z['mode']==mode and z['context']==ctx)
    modes=[('solo','単独判断'),('learned','学習した要求'),('time','時点を無作為化'),('kind','種類を交換'),('both','要求全体を交換'),('uniform','480問から無作為'),('common','同じ一問に固定'),('mix_answer','返答を混合'),('always','常に要求'),('first','常に第1案'),('sham','成否を混合して学習')]
    counter=T(['方策','同種4規則','未知2規則','追加22規則'],[[lab]+[pctval(entry(ctx,m)) for ctx in ['same','main','novel']] for m,lab in modes])
    freeze=T(['試験','単独','学習後','差'],[[lab,base(z),pctval(z),diff(z)] for lab,z in [('同種4規則',entry('same')),('未知2規則',entry('main')),('追加22規則',entry('novel'))]])
    ww=[r for r in curves if r['set']=='all' and r['run']=='rolling']
    growth=T(['追加の成否','単独','学習後','差','改善数'],[['約'+xv(round(float(r['avg_trials']))) if i else '0',base(r),pctval(r),diff(r),r['rule_wins']+'/24'] for i,r in enumerate(ww)])
    final=[r for r in curves if r['set']=='all' and r['block']=='12']
    def compare(i,k):
        r=final[i]
        return pct(r[k],r['n8'])
    checks=T(['約10万件の後','初回','追試'],[[lab,compare(0,k),compare(1,k)] for k,lab in [('solo','単独判断'),('right','学習した要求'),('mixed_hits','時点固定で種類を交換'),('time_hits','同じ回数で時点を無作為化'),('always_hits','毎回要求')]])
    effects=T(['変えた部分','初回の差','追試の差'],[[lab,delta(final[0][k],3),delta(final[1][k],3)] for k,lab in [('mixed_pp','質問の種類'),('time_pp','質問する時点'),('always_pp','毎回要求との比較')]])
    split=[]
    for (k,),v in group([r for r in read('runs') if r['context']=='split' and r['mode']=='learned'],'held').items():
        t=matched(v);split.append([k[0]+' と '+k[1],base(t),pctval(t),diff(t)])
    detail=T(['規則','反転数','凍結','再学習後','追試'],[[r['rule'],r['flips'],diff(r),delta(r['rolling_pp']) if r['rolling_pp'] else '—',delta(r['replication_pp']) if r['replication_pp'] else '—'] for r in rules])
    states=[]
    for (k,),v in sorted(group([r for r in read('timing') if r['context']=='main'],'ties').items()):
        d=matched(v);states.append([k if k!='5' else '5以上',xv(d['n']),xv(d['ask']),ask(d),diff(d)])
    bins=[]
    for name,lab in [('repeat','元の4種'),('shift','反転14の4種'),('wide','残り全26種')]:
        z=[r for r in read('recheck') if r['rule'] in ('5','6') and r['condition']==name];d=matched(z)
        bins.append([lab,base(d),pctval(d),diff(d)])
    return f"""<!doctype html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>いつ、どんな刺激を頼むか｜Arise × 極論実験</title><style>{(P/'style.css').read_text(encoding='utf-8')}</style></head>
<body id="top"><header><div class="top"><span>Arise × 極論実験　成否による学習</span><span>2026.12.31</span></div>
<h1>いつ、どんな刺激を頼むか。<br>成否だけで学べるか</h1>
<p class="lead">質問を選ぶ手掛かりは、判断した後に届く「当たり」「外れ」だけです。学んだ方法を初めての課題に持ち込むと、正答率が上がる場合と下がる場合がありました。</p>
<div class="key"><p><strong>新しい環境でも学び続けると、単独判断の79.19%から80.47%へ改善しました。</strong> 課題の切り替えは知らせていません。各環境で約10万件の成否を経験した後の結果です。</p><p>質問の種類を選び分ける効果は確認できました。質問を控えるタイミングが毎回質問する方策を上回るところまでは確認できませんでした。</p></div>
<nav><a href="#test">初見の成績</a><a href="#learn">再学習</a><a href="#ablate">何が効いたか</a><a href="#why">反転の分析</a><a href="#method">設計と限界</a></nav></header>
<main><section id="test"><div class="part"><span>01　学習を止めて転用</span><span>主試験</span></div>
<h2>初めての課題で、すぐに役立つか</h2>
<p>4つの条件から出席を予測する課題です。全16タイプのうち8タイプを観測し、合う判断規則を5案まで残します。相手は正解を知りません。候補のどれかに対して条件を一つ反転し、判定が変わるかを調べます。</p>
<article><div class="pill">実際に選ばれた質問を言葉にすると</div><p>「第4案では、条件を一つ変えるだけで結論が変わる人が、16タイプ中14タイプ以上いますか」</p><p>返答が「はい」なら第1案、「いいえ」なら第4案を採用しました。どちらを採るかも過去の成否から学びました。</p><small>乱数種8201、5案が同点のとき。内部の質問番号は無作為に付け替えています。相手は実際の出欠や採用すべき案を教えません。</small></article>
<p>4種類の規則で学び、質問を選ぶ方法と返答後の判断を固定しました。前回と同じ2種類を主要な転用先にし、さらに未使用の22種類をすべて試しました。</p>
{freeze}
<small>差の単位はパーセントポイント。各規則は10乱数種 × 2,400履歴 × 未観測8件。数値は丸める前に差を求めています。</small>
<p>未知2規則では48,000履歴中34,932回質問しました。誤りを32,349件直し、正しかった35,035件を誤りに変え、差し引き2,686件減りました。10回の学習のうち改善1回、同点1回、悪化8回でした。</p>
<p>追加22規則では16種類で改善し、6種類で悪化しました。10回の学習では平均正答率が7回上がり、3回下がりました。</p>
<details><summary>首位が何個並ぶと質問したか</summary>{T(['同点数','履歴','質問','質問率','正答率差'],states)}
<p>候補が一意の1,002履歴では全て質問を控えました。真の規則を候補の範囲に含めたため、この条件で同点がなければ首位は必ず正解です。学習器にはその性質を教えていません。</p>
<p>一方、どの案に替えても正答数が増えない14,206履歴でも9,584回質問しました。改善できる履歴は試験後に採点者が全5候補を比較して特定しました。</p></details>
<details><summary>同じ試験入力で比較した11条件</summary>{counter}<p>各列は正答率です。「同じ一問」は訓練時に最も多かった状態の最終候補を使います。返答の混合は同じ状態・同じ質問の履歴内で行います。成否の混合では別に学習し、順位自体の成功率を初段で残しました。</p></details>
<details><summary>未知にする2規則を入れ替えた全15組</summary><p>各組を別の3乱数種で再学習しました。4組で改善し、11組で悪化しました。各組で訓練用の4規則は一部重なります。</p>{T(['未知の組','単独','学習後','差'],split)}</details></section>
<section id="learn"><div class="part"><span>02　成否を受け取り続ける</span><span>追加試験</span></div>
<h2>切り替わったと知らずに学び直せるか</h2>
<p>元の環境で学んだ各状態の上位5問と無質問を残し、定期的に順位と質問を選び直す仕組みにしました。元の4規則の環境で6周期動かし、同じ内部状態から24通りに分けました。それぞれ別の未知規則に、周期の途中で移ります。</p>
<p>いつ切り替わったか、どこが変わったかは知らせず、試した手の正誤だけを返しました。途中の点検は同じ評価用の履歴を使い、その結果は学習に戻していません。</p>
{growth}
<small>全24規則を等しく集計。改善数は、規則ごとに10回分を合算して単独を上回った規則数です。0件の行は6周期の準備後で、上の凍結した試験とは開始条件が異なります。</small>
<p><strong>約10万件の時点で24種類すべてが改善し、乱数を変えた追試では23種類が改善しました。</strong> 規則と乱数種の組で見ると、初回は240組のうち168組、追試は176組の改善です。途中の改善は単調ではありません。</p>
<p>特に、初見で成績が落ちた規則5と6は、再学習後に合わせて単独比＋0.41ポイント、追試では＋0.35ポイントになりました。</p>
<details><summary>成否を集めるための試行も含めるとどうなるか</summary><p>再学習中は質問と採用順位を無作為に試す時間があります。新環境での探索中の正答率は初回{pct(final[0]['explore_right'],final[0]['feedback'])}、追試{pct(final[1]['explore_right'],final[1]['feedback'])}でした。1履歴につき1点での判定です。表の正答率は、各点検時に学んだ選択を固定し、別の履歴の8点を採点した値です。試行錯誤の費用を含む通算の優位性は示していません。</p></details></section>
<section id="ablate"><div class="part"><span>03　質問の内容と時点</span><span>約10万件の成否の後</span></div>
<h2>何を頼むかの方が、いつ頼むかより効いた</h2>
{checks}
<p>質問した履歴を固定して、使った質問番号だけを履歴間で入れ替えました。別の検査では、質問の総数を揃えて時点だけ無作為にし、その状況での学習済みの最良質問を使いました。どちらも入れ替えた先で相手の返答を計算し直しています。</p>
{effects}
<small>学習した要求の正答率から比較相手を引いた差。単位はポイント。正なら学習した方が高いことを示します。</small>
<p>初回の質問率は{ask(final[0])}。毎回頼む場合より約11％少ない回数で、正答率の差は0.01ポイント程度でした。質問に費用を設定していないので、どこまで回数を減らすのが最適かは分かりません。</p></section>
<section id="why"><div class="part"><span>04　初見で成績を落とした理由</span><span>事後分析</span></div>
<h2>条件を一つ変えると、何人の判定が変わり得るか</h2>
<p>真の出席規則について、16タイプのそれぞれで、どれか1条件を反転させるだけで出欠が変わるかを試験後に調べました。これを表で「反転数」と呼びます。学習者に渡す質問の返答は、手元の候補についてだけです。</p>
{T(['追加22種類の性質','改善','悪化'],[['反転数が13以下','16種類','0種類'],['反転数が14以上','0種類','6種類']])}
<p>主試験の規則5・6もどちらも14でした。この分かれ方は新たな乱数種で最初から学び直しても再現しました。13と14の境目は結果を確認してから見つけたもので、他の課題についての法則とはいえません。</p>
<details><summary>訓練に使う規則を変えると、成績の正負が変わる</summary>
<p>規則5・6を訓練から外し、学習量は揃えました。反転数が14の別の4種で訓練すると、初めての5・6でも改善しました。残る全26種で訓練すると悪化しました。</p>
{T(['訓練した規則','単独','学習後','差'],bins)}
<p>この比較は実験者が試験結果を見て訓練環境を選んでいます。学習者が必要な環境を見抜いたとは扱いません。</p></details>
<details><summary>全規則の正答率の差を照合する</summary>{detail}
<small>単位はポイント。規則1〜4が訓練用、5〜6が主試験、Nで始まる行が既存と置換で重ならない22種類です。最後の2列は約10万件の成否の後です。同じ分類の10回を先に合算しています。</small></details></section>
<section id="method"><div class="part"><span>05　実験者が用意したもの</span><span>適用範囲</span></div>
<h2>基準を教えない範囲</h2>
<p>以前のAriseの質問生成と極論実験の出席規則・刺激の仕組みを再使用しました。学習側が見るのは、上位5案の中で首位に並ぶ案の数、意味を伏せた質問番号、返答1ビット、採用順位、成否1ビットです。どの入力で当たったか、他の案の成否、真の規則、いつ何を求めるべきかを渡していません。</p>
<p>候補166通り、質問480通り、状態の表し方、成功の定義、探索の回数と更新の手順は実験者が決めました。質問の文章をゼロから発明できるか、他者の助けが不可欠か、人間でも同様に学ぶかは測っていません。</p>
<details><summary>学習手順と、結果を読むときの注意</summary>
<p>各学習は120万件の無作為試行で返答ごとの採用順位を推定し、上位24問を選びます。別の24万件で5問、14万4千件で1問まで絞り、9万6千件でその質問と無質問を比較します。計168万件です。各段階で成否を一括処理します。</p>
<p>再学習では1周期8,000件、前半4,800件で順位を、後半3,200件で質問を再評価します。直近4周期を保持します。追試も最初の5問の候補は共通です。質問内容と質問時点の効果は別々に壊した比較で、足し合わせることはできません。</p>
<p>同じ有限個の規則から反復抽出しています。未使用の規則も仮説候補には入っています。数字はこの計算実験での記述で、独立した被験者への効果ではありません。改善と悪化の小さい差には乱数による変動もあります。</p>
</details><p class="note">同梱の再現用一式に、実行計画、何を追加したかの記録、全方策、規則別の集計、検算コードが入っています。</p></section></main>
<footer><span>Arise × Extreme Claims</span><a href="#top">先頭に戻る ↑</a></footer></body></html>"""
if __name__=='__main__':(P/'Arise-Feedback.html').write_text(plots(),encoding='utf-8')
