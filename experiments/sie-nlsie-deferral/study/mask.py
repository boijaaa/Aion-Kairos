from pathlib import Path
import random, sys
base=Path('assessment')
for k,start in enumerate((10,18)):
    if str(k+1) not in sys.argv: continue
    fs=[Path(f'records/u{i}/r{t}') for i in range(start,start+8) for t in (2,3)]
    random.Random(7591+k).shuffle(fs)
    key={f'Z{k}{i:02d}':f for i,f in enumerate(fs)}
    (base/f'key{k+1}.txt').write_text(''.join(f'{a} {b}\n' for a,b in key.items()))
    prompt=Path('protocol/'+['one','two'][k]+'.txt').read_text()+'\n\n'
    prompt+='\n'.join(t for t in Path('protocol/plan.md').read_text().splitlines() if t.startswith(('- 主判定','- 問1の基準','- 狭い判定')))+'\n\n'
    for a,f in key.items():
        prompt+='\n### '+a+'\n'+f.read_text().strip()+'\n'
    (base/f'masked{k+1}.txt').write_text(prompt)
