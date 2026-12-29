from pathlib import Path
import json,sys
d=Path(__file__).resolve().parent
sys.path.insert(0,str(d.parent.parent/'genesis'))
from judge import ids,swap,check,first_use
a=swap(0,1)
b={'h2':(a,ids),'h5':(ids,ids),'h9':(ids,a)}
log=d/'history.jsonl'
def one(e):
    try:y='PASS' if first_use(e) else 'FAIL'
    except (ValueError,SyntaxError,RecursionError):y='INVALID'
    with log.open('a') as f:f.write(json.dumps([e,y],ensure_ascii=False)+'\n')
    print(y,flush=True)
for e in (sys.argv[1:] if len(sys.argv)>1 else (x.strip() for x in sys.stdin)):one(e)
