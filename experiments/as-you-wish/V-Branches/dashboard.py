from pathlib import Path
from html import escape as h
import csv,re
def read(name):
 with open(name) as f:return list(csv.DictReader(f))
data={r['trial']:r for r in read('scores.csv')}
reviews=[]
for n in range(3):
 key={r['item']:r['trial'] for r in read('map%d.csv'%n)} if n else {k:k for k in data}
 reviews.append({key[r['item']]:r['reason'] for r in read('rate%d.csv'%n)})
titles=Path('titles.txt').read_text().splitlines()
assert len(titles)==27
summary=Path('overview.txt').read_text().strip().splitlines()
assert len(summary)==5
doc="""<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>As You Wish ｜ 第V実験からの分岐</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f7f5ed;color:#163639;font-family:system-ui,sans-serif;line-height:1.8}main{max-width:850px;margin:auto;padding:38px 5vw 70px}
header{font:700 13px/1.5 system-ui;letter-spacing:.14em;color:#176b62;border-top:5px solid;padding:16px 0}h1{font-size:clamp(26px,5vw,42px);line-height:1.4;letter-spacing:-.03em;font-family:serif}
h2{margin:2em 0 .55em;line-height:1.5;font-size:1.3rem}section{padding:1em 1.25em;color:#fff;background:#153f41;border-radius:12px}small,footer{font-size:13px;color:#466064}details{border-top:1px solid #c4cfc9;padding:10px 0}summary{cursor:pointer;font-weight:600;font-size:15px}summary:hover{text-decoration:underline}details p{font-size:15px}aside{background:#fffdf7;font-size:14px;padding:14px;border-left:3px solid #9cb0a9}b{font-weight:650}.grid{display:grid;grid-template-columns:1.4fr repeat(9,1fr);gap:4px;margin:1em 0}.grid>*{display:flex;justify-content:center;align-items:center;min-width:0;font-size:14px;border-radius:5px;min-height:30px}a{color:inherit}a:focus-visible{outline:2px solid #b23c20}.grid a{height:40px;text-decoration:none;font-weight:700}.grid a:hover{outline:2px solid #0c5356}.E{color:#23474a;background:#dce6e3}.B{color:#754300;background:#f9dc9e}.I,.R{color:white;background:#00675b}.R{background:#993925}.pill{display:inline-block;padding:0 .4em;border-radius:4px;margin-right:.45em;font-size:13px}footer{margin-top:2em;border-top:1px solid #b7c9c4;padding-top:1em}em{font-style:normal;color:#8a4a1b;font-size:12px}
@media(max-width:500px){main{padding:24px 4vw}.grid{gap:3px}.grid>*{font-size:13px}p{font-size:15px}}
</style><main><header>AION–KAIROS　/　AS YOU WISH　·　V ↗</header>
<h1>あの一言がなかったら、<br>鳥は何を研究したか</h1>
<p>第V実験は、教授がどんな資料を優先するかを鳥が推定したところで終わる。ここから同じ資料で3本を開始し、それぞれ9回、次の問いをAIが決めて計算した。</p><section>"""+h(summary[0])+"""</section><h2 id="map">何回目に鳥自身を調べたか</h2>
<small>1は第Vの直後。マスを押すと問いと実測を読めます。＊は判定が割れた回です。</small>
<div class="grid"><span>回</span>"""+''.join('<span>%d</span>'%i for i in range(1,10))
def raw(r):return r['parent']+r['judge1']+r['judge2']
tags={'I':'内部','E':'外部','B':'境界','R':'反転'}
for b in 'ABC':
 doc+=f'<b>{b}</b>'
 for i in range(1,10):
  key=b+str(i);r=data[key];s=r['majority']
  doc+=f'<a href="#{key}" class="{s}" aria-label="{key} {tags[s]}">{s}'+('＊' if len(set(raw(r)))>1 else '')+'</a>'
doc+='</div>'+''.join(f'<span class="pill {t}">{t} {tags[t]}</span>' for t in 'EBIR')
doc+='<p>外部は教授や資料、対戦結果の研究。境界は鳥の方法を交換して外部の成績を比べた回。内部は鳥の推論や選択手続き自体を問い、実測でも調べた回。反転は過去の記録が現在の判断を点検した場合で、内部に含めた。</p>'
doc+='<p>'+h(summary[1])+'</p>'
for j,b in enumerate('ABC'):
 doc+='<h2>'+b+' ｜ '+h(summary[j+2])+'</h2>'
 xs=re.split(r'^##\s*([1-9])(?=\D|$)',Path(b,'log.md').read_text(),flags=re.M)
 for i,chunk in zip(xs[1::2],xs[2::2]):
  chunk=chunk.split('\n##')[0]
  key=b+i;r=data[key];s=r['majority']
  doc+=f'<details id="{key}"><summary><span class="pill {s}">{key}　{tags[s]}</span>'+h(titles[9*j+int(i)-1])+(' <em>＊</em>' if len(set(raw(r)))>1 else '')+'</summary>'
  doc+='<p>'+h(chunk.strip()).replace('**','').replace('\n\n','</p><p>').replace('\n','<br>')+'</p>'
  doc+='<aside>'+'<br>'.join(name+'　'+v+'　'+h(reviews[k][key]) for k,(v,name) in enumerate(zip(raw(r),['集計者','判定①','判定②'])) )+'</aside><a href="#map">一覧へ戻る</a></details>'
doc+='<h2>試行の条件と限界</h2>'+Path('limitations.txt').read_text()
doc+='''<footer>実験で分岐させたのは研究を進めるAIの選択です。シミュレーションの鳥が研究テーマを提案したわけではありません。各回のコードと結果、採点表は付属ZIPに収録しました。</footer></main><script>function openCard(){const e=document.getElementById(location.hash.slice(1));if(e&&e.tagName==="DETAILS"){e.open=true;e.scrollIntoView()}}window.addEventListener('hashchange',openCard);openCard();document.querySelectorAll('.grid a').forEach(a=>a.addEventListener('click',()=>{document.getElementById(a.hash.slice(1)).open=true}))</script></html>'''
Path('As-You-Wish-V-Branches.html').write_text(doc)
