from pathlib import Path
from hashlib import sha256
p=Path('protocol')
def get(x):
    return {a[0]:a[2:] for a in (p/(x+'.txt')).read_text().splitlines()}
for i,name in enumerate(['one','two']):
    for j,arm in enumerate(['DABC','BCAD'][i]):
        for k,role in enumerate('sn'):
            rid='u'+str(10+8*i+2*j+k)
            r=Path('records')/rid
            r.mkdir(exist_ok=True)
            t=get('role')[role]+'\n\n'+(p/(name+'.txt')).read_text().strip()+'\n\n'+get('arms')[arm]+'\n'
            for step in '123':
                (r/('q'+step)).write_text((t if step=='1' else '')+get('steps')[step]+'\n')
            print(rid,name,arm,role)
