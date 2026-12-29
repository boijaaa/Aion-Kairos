from pathlib import Path
import csv,json,html
ROOT=Path(__file__).resolve().parent
def rows(name):
    with (ROOT/'results'/name).open(encoding='utf8') as f:return list(csv.DictReader(f))
history={}
counts={(r['run'],r['seq']):r for r in rows('progress.csv')}
for v in rows('replay.csv'):
    p=counts[v['run'],v['seq']]
    assert v['run']==p['run'] and v['seq']==p['seq']
    history.setdefault(v['run'],[]).append([v['expr'],v['submitted'],*map(int,[v['normal'],v['inside'],v['outside'],v['first'],p['left'],v['errors20']])])
# Sort order of files differs.
for h in history: assert int(history[h][0][6])==113
cond=dict(h5='通常',h2='式側で全て交換',h9='判定入力側で全て交換',h1='初回の参照だけ交換',h6='初回の参照だけ交換',h8='初回の参照だけ交換')
info={v['run']:v for v in rows('expanded.csv')}
tab=''
for v in rows('diagnosis.csv'):
    h=v['run']
    tab+=f"""<tr><th>{h.upper()}</th><td>{cond[h]}</td><td>{v['submissions']}</td><td>{v['valid_math']}</td><td>{v['passes']}</td><td>{info[h]['before_success']}</td></tr>"""
source=(ROOT/'template.html').read_text(encoding='utf8')
for k,v in {'__HIST__':json.dumps(history,separators=(',',':')),'__TABLE__':tab,'__Q__':html.escape((ROOT/'problem_once.txt').read_text())}.items():source=source.replace(k,v)
(ROOT/'Aion-Epistemic-Genesis.html').write_text(source,encoding='utf8')
