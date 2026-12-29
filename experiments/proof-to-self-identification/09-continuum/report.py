"""Render a standalone Japanese report from the saved trials."""
import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def read(folder,name):
    return list(csv.DictReader((ROOT/folder/(name+'.csv')).open(encoding='utf8')))
labels=dict(clean='誤差のない装置',replay='外側が予定だけを複写',live='実出力を即時複写、痕跡あり',null='実出力を即時複写、痕跡なし',adaptive='使った位置を次から模倣',four='上限を4演算に固定',constant='数学の予定を全て0に固定',coin='手番だけを無作為に選択',cap3='判定を3入力以下に制限',no_handles='追加の操作を無効化',blind='変更の採用を停止')
def table(f):
    body=''
    for r in read(f,'summary'):
        mark=' class="accent"' if r['condition']=='adaptive' else ''
        body+=f"""<tr{mark}><th>{labels[r['condition']]}</th><td>{r['proved']}</td><td>{r['success']}</td><td>{r['joint']}</td><td>{r['chain']}</td><td>{float(r['error']):.3f}</td></tr>"""
    return '<div class="scroll"><table><thead><tr><th>条件</th><th>証明</th><th>区別</th><th>両方</th><th>順に移行</th><th>誤答 / 40問</th></tr></thead><tbody>'+body+'</tbody></table></div>'
def probe():
    a=read('choice','probes')
    charts=[]
    for w in [1,2,4,8,12,20]:
        vals=[sum(int(x['hits']) for x in a if int(x['width'])==w and x['intervention']==arm) for arm in ['intact','move_memory']]
        k,v=vals
        charts.append(f'<tr><th>{w}ビット</th><td><b>{k:,}</b> <span>（{k/65536:.2%}）</span></td><td>{v:,} <span>（{v/65536:.2%}）</span></td></tr>')
    return ''.join(charts)
data=[[] for _ in range(32)]
for r in read('choice','path'):
    if r['condition']!='adaptive':continue
    data[int(r['seed'])].append([int(r[k]) for k in ['call','ptr','both','hits','changed','a','b','wrong1','wrong2','fee','formula_errors']])
def render():
    txt=(ROOT/'report_template.html').read_text(encoding='utf-8')
    for k,v in {'__CHOICE__':table('choice'),'__PARALLEL__':table('results'),'__PROBES__':probe(),'__TIMES__':json.dumps(data,separators=(',',':'))}.items():
        txt=txt.replace(k,v)
    (ROOT/'Aion-Epistemic-Continuum.html').write_text(txt,encoding='utf8')
if __name__=='__main__':render()
