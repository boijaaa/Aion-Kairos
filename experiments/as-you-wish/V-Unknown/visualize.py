from pathlib import Path
from html import escape as e
import csv,json
from control import *
z=np.load('extra.npy')
grid={}
for r in csv.DictReader(open('stress.csv')):
 g,d,s=r['run'],int(r['depth']),int(r['offset'])
 k="ABC".index(g)
 packages=histogram(z[k].reshape(-1,68,16))
 hits=[(j//4-1,j%4+2) for j,p in enumerate(packages) if np.array_equal(p,packages[4*(s+1)+d-2])]
 assert len(hits)==int(r['pairs_left']) and len(set(y for x,y in hits))==int(r['depths_left'])
 grid[g+str(d)+str(s)]=[r['decoded'],[r['gap'+str(i)] for i in range(2,6)],hits]
assert len(grid)==36
logs=''
for m in 'ABC':
 for file,label in [('log.md','最初の実験'),('follow.md','追加試験')]:
  logs+='<details><summary>'+m+'　'+label+'</summary><pre>'+e(Path(m,file).read_text())+'</pre></details>'
doc=Path('layout.html').read_text().replace('__LOGS__',logs).replace('__GRID__',json.dumps(grid,ensure_ascii=False))
Path("As-You-Wish-V-Unknown.html").write_text(doc)
