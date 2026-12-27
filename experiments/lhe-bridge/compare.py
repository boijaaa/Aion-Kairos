"""Optional check against the published sequential gate, given a local experiment folder."""
import csv,sys
from pathlib import Path
if not __debug__:raise SystemExit('Use normal Python.')
root=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import run
assert (root/'features.csv').read_bytes()==(Path(run.__file__).parent/'features.csv').read_bytes()
count=0
for r in csv.DictReader((root/'thresholds.csv').open(encoding='utf8')):
    if r['metric']=='shared2':continue
    y=run.X.copy()
    y[12]=frozenset(s for i,s in enumerate(('01','04','08','16')) if int(r['mask'])>>i&1)
    D=run.matrix(y,r['metric'])
    path=run.replay(run.original if r['order']=='original' else run.chron,D,run.F(r['lower']))
    assert path==list(map(int,r['path'].split()))
    count+=1
print(count,'traces agree with published RSSI replay')
