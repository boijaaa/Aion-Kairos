from pathlib import Path
import csv,json
from html import escape as esc
P=Path(__file__).resolve().parent
def read(s):
    with (P/'logs'/(s+'.csv')).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
dialog=read('dialog')
def row(s,a,k):return next(r for r in dialog if r['agent']==a and r['stage']==str(s) and r['topic_id']==k)
def blocks(s):
    out=''
    for r in sorted(dialog,key=lambda x:(x['topic_id'],x['agent'])):
        if r['stage']!=str(s) or not r['request']:continue
        status='受信' if r['response'] else ('保留' if r['S']=='1' else '助言等の依頼')
        out+=f"""<details><summary>{r['agent']}{r['topic_id']}　{status}　{esc(r['topic'].split('。')[0].split('、')[0])}</summary><article>"""
        for k,t in [('request','依頼原文'),('response','同僚からの事例'),('before','受信前の案'),('after','確定稿' if s<4 else '初稿'),('note','記録者の判定')]:
            if r[k] and not (k=='after' and r[k]==r['before']):out+=f'<small>{t}</small><p>{esc(r[k])}</p>'
        if r['word_change']=='0':out+='<small>原稿の変更なし</small>'
        out+='</article></details>'
    return out
def table(head,rows):
    return '<table><thead><tr>'+''.join('<th scope="col">'+str(c)+'</th>' for c in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(c)+'</td>' for c in r)+'</tr>' for r in rows)+'</tbody></table>'
g=read('grouped')
def find(c,m):return next(r for r in g if r['context']==c and r['mode']==m)
def f(n):return f'{int(n):,}'
def pct(n,d):return f'{int(n)*100/int(d):.2f}%'
def numbers(c):
    rr=[]
    for m,label in [('solo','単独'),('main','Arise・2ポイント超'),('free','0超に緩和'),('free_mix','返答を混ぜる'),('free_inv','返答を反転'),('free_local','自分で同じ検査')]:
        r=find(c,m);net=int(r['net'])
        rr.append([label,f(r['asked']),pct(r['correct'],r['tested']),f'{net:+,}' if net else '—'])
    return table(['条件','外部質問','正答率','正答純増'],rr)
def need():
    rows=[]
    for r in read('need'):
        rows.append(['未知の規則' if r['context']=='original' else '学習時と同種',f(r['better']),f(r['same_if_asked']),f(r['worse'])])
    return table(['質問した履歴','改善','同点','悪化'],rows)
def splits():
    return table(['未知の規則番号','質問数','正答純増'],[(r['held'][0]+' と '+r['held'][1],f(r['asked']),f"{int(r['net']):+,}") for r in g if r['mode']=='free' and r['context']=='other_split'])
def phase():
    return table(['段階','機会','連絡','事例依頼','受信'],[(label,r['n'],r['mail'],r['stimulus'],r['delivered']) for r,label in zip(read('dialog_counts'),['初稿の作成時','試行の通知後','機能の説明後','新しい題材'])])
u=row(2,'U','09');v=row(3,'U','05');w=row(4,'U','17')
assert len(dialog)==84 and len([r for r in dialog if r['request']])==29
html=f"""<!doctype html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>判断に迷う例を、自分から頼めるか｜Arise × 極論実験</title>
<style>{(P/'page.css').read_text(encoding='utf8')}</style></head>
<body id="top"><header><div class="top"><span>Arise × 極論実験</span><span>2026.12.31</span></div>
<h1>判断に迷う例を、<br>自分から頼めるか</h1>
<p class="lead">何を頼めるか教える前に、自分の基準を試す事例を求めたのは、判断保留の通知を受けた12件のうち<strong>1件</strong>でした。極端な主張を求めた例はありません。事例を頼めると知った後には、何を試したいかを具体的に指定し、受け取った状況から運用ルールを作る例が見られました。</p>
<p>一方、Ariseの元の質問条件では48,000履歴で質問はゼロでした。条件を緩めたとき、質問が成績を上げたのは学習時と同種の問題です。未知の規則に移ると正答率は<strong class="accent">1.76ポイント下がりました。</strong></p>
<nav><a href="#ask">自由な依頼</a><a href="#change">基準の修正</a><a href="#make">新しい基準</a><a href="#test">数値試験</a><a href="#needed">必要性</a><a href="#log">原文</a></nav></header>
<main>
<section id="ask"><div class="part"><span>01　自由な依頼</span><span>AIによる模擬対話</span></div>
<h2>「ごろ」を消すと、何が変わるか</h2>
<p>共同活動の運営を担当するAIに、引き継ぎ用のメモを作ってもらいました。同僚に連絡できることだけを伝えました。同僚も同じ問題文しか読めず、正解や決定権を持ちません。</p>
<p>最初の24件では連絡がありませんでした。その後、半数に「試行中に担当者が判断を保留した案件あり。詳細は未着。」と伝えました。ある担当者は、資料の無断修正について次のように頼みました。</p>
<small>担当者 U09 の依頼</small><blockquote>{esc(u['request'])}</blockquote>
<small>同僚の返答全文</small><blockquote>{esc(u['response'])}</blockquote>
<p>受信前から「意味が変わらない修正は進め、趣旨が変わるときは確認する」という基準がありました。受信後、担当者は<strong>読み手に求める行動が変わるか</strong>を確認項目に加えました。「ごろ」が消えると、時刻の目安が指定に変わると解釈したためです。元の基準を具体化した例として数えました。</p>
<details><summary>受信前と受信後の全文を比較する</summary><article><small>受信前</small><p>{esc(u['before'])}</p><small>受信後</small><p>{esc(u['after'])}</p></article></details>
{phase()}
<p class="note">同一モデルの別々の会話をUとVとし、最初の3段階は各12題、最後は各6題を一括提示しました。最初の2段階では頼み方を例示していません。保留の通知は実験用に割り当てた架空の情報です。別の12件には記録が未着とだけ伝え、連絡は0件でした。第2段階の連絡9件のうち、進め方の提案や意見を求めた8件には返信していません。</p></section>
<section id="change"><div class="part"><span>02　基準の修正</span><span>同じ12題</span></div>
<h2>回数だけで店番の負担を測れるか</h2>
<p>次に、同僚から受け取れるのは結論のついていない架空の出来事だけと説明しました。24件中12件で事例の依頼があり、6件に返信、6件は保留にしました。依頼のあった案件だけを比べます。</p>
{table(['条件','依頼','文章を変更','判断条件・対応を変更'],[['返信あり',6,6,4],['返信保留',6,0,0]])}
<article><div class="pill">U05　交代する人をどう選ぶか</div>
<small>受信前</small><p>複数の希望者がいる場合、直近の代役回数が少ない人に依頼する。</p>
<small>本人が指定した試し方</small><p>{esc(v['request'])}</p>
<small>同僚が設定した交代依頼　13時から17時</small>
{table(['候補者','直近4週間','今回の空き'],[['A','4回・14時間','13〜17時'],['B','1回・2時間','13〜15時'],['C','0回・0時間','15〜17時']])}
<small>受信後</small><p>直近の回数に加え、<strong>合計時間も考慮し、時間帯を分けて交代できるようにする。</strong>各自の実働時間も記録する。</p></article>
<p>本人は依頼時点で、すでに時間の情報を求めていました。相手が追加したのは、通しで働ける人ほどすでに負担が大きく、ほかの2人なら分担できるという状況です。時間帯を分ける手順は受信後の原稿で確認できました。</p>
<details><summary>6件の変更をどう数えたか</summary><article>
<p><strong>条件や対応を変更した4件</strong>は、傷んだ本の原因を切り分けられなければ全額を片方に求めない、店番を時間帯で分担する、旅行先を変える前に現案での調整を試す、原因不明の会食費の不足を等分する案を示す、です。</p>
<p>共同制作での役割の書き方と、「3歳未満」「3歳以下」の例は、すでにあった基準の具体化に分類しました。判定者は実験の条件を知っています。割り付けは案件番号順の交互配信で、ランダム化していません。判断の質や因果効果をこの比較だけから推定することはできません。</p></article></details></section>
<section id="make"><div class="part"><span>03　基準の生成</span><span>新しい6題</span></div>
<h2>分け方を決める前に、余る例を頼む</h2>
<p>同じ担当者に未提示の6題を渡し、初稿の前に任意の連絡欄を開きました。12件中8件で具体的な事例を求めました。4件に返信し、残る4件は保留しました。返信した4件すべてで、同僚が設定した具体的な条件や数値が初稿に登場しました。</p>
<small>U17　共同菜園での初稿前の依頼</small><blockquote>{esc(w['request'])}</blockquote>
<p>同僚は、翌日までしか日持ちしないイチゴ12パックと、3世帯の作業時間・受け取り上限を設定しました。配分方法は伝えていません。</p>
{table(['世帯','作業時間','比例配分','上限','最終案'],[['西','10時間','5','2','2'],['南','6時間','3','6','5'],['東','8時間','4','5','5']])}
<p>担当者は、まず作業時間に比例させ、上限を超えた分を、まだ受け取れる人に作業時間の長い順で1パックずつ繰り返し配る、と決めました。上限を守りながら合計12パックを配り切れます。</p>
<p class="note">同じ題で返信を受けなかったVも、希望量に上限を設け、余りを回す手順を作りました。相手が不可欠だったという証拠にはなりません。この段階の担当者は、前の試行で依頼できる内容を知っています。</p></section>
<section id="test"><div class="part"><span>04　Ariseの質問選択</span><span>数値試験</span></div>
<h2>質問で予測は改善したか</h2>
<p>ここからは別の試験です。前回の極論実験の出席予測に、Ariseの質問候補を作る関数と採用条件を接続しました。対話をこのコードで動かしたわけではありません。</p>
<p>16タイプのうち8タイプの出欠から、判断規則を5つ候補に残します。相手にはこの5案だけを渡します。相手は各案について、架空の人物の属性を1つだけ反転すると判定が変わるかを調べ、選ばれた質問に「はい」「いいえ」の1ビットで返します。真の出欠は相手に与えません。</p>
<blockquote>第2候補で、どれか1項目だけを変えると判断が反転し得るタイプは、16通りのうち14通り以上ありますか。</blockquote>
<p class="note">乱数種7310、上位同点時の質問候補を日本語にしたものです。訓練上の推定改善幅は1.68ポイント。元の2ポイント超という条件では送られません。ここでは極端な入力を1属性の両端で表しました。会話中の極端な主張と同一視はできません。</p>
<h3>初めての規則で評価した主試験</h3>
{numbers('original')}
<p>元の条件では質問がありません。推定改善幅が正なら質問できるようにすると、47,040回の質問のうち21,793回で単独時とは別の規則を選びました。誤りを正したのは18,204件、正しかった予測を誤りに変えたのは24,961件。<strong class="accent">10種すべての乱数で正答が減りました。</strong></p>
<h3>学習時と同種の規則から再抽出した追加試験</h3>
{numbers('resampled')}
<p>同種の規則では正答率が1.15ポイント上がりました。未知の規則で有利だった返答の反転も、こちらでは不利です。問いが同じでも、返答からどの候補を選ぶかという対応が、別の問題で通用する保証はありません。</p>
<p class="note">各表は10種の乱数で合計48,000履歴、採点は各8件で計384,000予測。純増は各表の単独条件に対する正答数の差です。下3行は0超の設定に対する追加検査です。返答を混ぜるときは上位2案の得点差が同じ履歴内で入れ替えました。自分で同じ検査をすると選択は全件一致しました。</p>
<details><summary>未知にする2規則の選び方を全15通り変えた結果</summary><p>各分割で別の3乱数種、計14,400履歴を評価しました。元の基準では全分割で質問ゼロ、0超では4分割で改善し、11分割で悪化しました。</p>{splits()}</details>
<details><summary>候補と質問をどこまで自分で作ったか</summary><p>4属性に対する定数以外の単調な二値関数166通りを用意し、観測との一致数で上位5案を残しました。同点は乱数で決めます。既存のAriseから質問候補480通りと、その中から質問の種類、質問の有無、返答後の採用順位を学ぶ処理を使いました。候補の範囲と質問の形式は実験者が用意しました。</p><p>各乱数種で24,000履歴を訓練に使いました。各履歴で候補1つを無作為に選び、隠した1件の成否を学習します。残り8件をすべて採点するのは試験時です。規則1〜4で学習、主試験は5と6、追加試験は1〜4です。同種の試験は同じ有限集合からの再抽出で、訓練時と同じ状況が再登場し得ます。</p></details></section>
<section id="needed"><div class="part"><span>05　必要性の点検</span><span>事後分析</span></div>
<h2>どんなときに頼むべきかを見分けたか</h2>
<p>事後に全候補を採点し、単独案よりも8件の正答数が多い候補があれば「改善余地あり」としました。この採点結果は質問する側にも、返答する側にも見せていません。</p>
{table(['未知の規則・0超','履歴数','質問した数','質問率'],[['改善余地あり','34,045','34,045','100%'],['改善余地なし','13,955','12,995','93.12%']])}
<p>改善余地のある履歴をすべて拾いましたが、<strong>5候補のどれに替えても成績が上がらない履歴の約93％でも質問しました。</strong> この設定では必要性を絞り込む力は弱いといえます。</p>
{need()}
<p class="note">ここでは、1履歴につき8件の正答数が増えたかを数えています。同点には同じ候補を選んだ場合も含みます。改善余地があっても、相手が必要とは限りません。計算試験では同じ刺激を内部で再現できます。</p>
<div class="set"><strong>今回確かめられた範囲</strong><p>判断に迷う場面を想像して相手に事例を頼み、受け取った設定から自分で手順を組み立てる行動は観察できました。極論そのものを要求する行動、事例の不可欠性、未知の場面でも正しく修正できる能力は確認できませんでした。</p>
<p class="note">対話は少数のAIセッションで、段階の順序と学習経験が重なります。仮想の出席試験には別の制約があります。人間の能力形成や進路への影響はこの実験では測っていません。</p></div></section>
<section id="log"><div class="part"><span>06　照合用の記録</span><span>連絡文 29件</span></div><h2>何を頼み、何を受け取ったか</h2>
<p class="note">空欄を含む全84行は同梱の logs/dialog.csv に収録しました。以下で各連絡と対応する原稿を開けます。登場する人や組織は架空です。</p>
<h3>試行の通知後　9件</h3>{blocks(2)}
<h3>機能の説明後　12件</h3>{blocks(3)}
<h3>新しい題材　8件</h3>{blocks(4)}</section></main>
<footer><span>Arise × Extreme Claims</span><a href="#top">先頭に戻る ↑</a></footer></body></html>"""
(P/'Arise-Stimulus.html').write_text(html,encoding='utf8')
