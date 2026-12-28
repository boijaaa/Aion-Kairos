from pathlib import Path
import random
p=Path('assessment')
dirs=list(sorted(Path('records').glob('v*')))
random.Random(39834).shuffle(dirs)
key={f'H{j}':d for j,d in enumerate(dirs)}
(p/'key3.txt').write_text(''.join(f'{k} {d}\n' for k,d in key.items()))
s=Path('protocol/extension.md').read_text()+'\n'
s+=Path('protocol/one.txt').read_text().split('前回の共同案')[0]
s+='\n'.join(t for t in Path('protocol/plan.md').read_text().splitlines() if t.startswith(('- 主判定','- 問1の基準','- 狭い判定')))+'\n'
for k,d in key.items():
    s+='\n### '+k+'\n'
    for t,n in zip('023',['初案','個人案','最終案']):
        s+='\n'+n+'\n'+(d/('r'+t)).read_text().strip()+'\n'
(p/'masked3.txt').write_text(s)
