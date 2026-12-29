"""Self-checks against false proofs and an altered synthesis record."""
import json,copy
from pathlib import Path
from certificate import prove
from verify import verify_one,check
from solver import runner

def audit(folder):
    main=json.loads((folder/'main.json').read_text(encoding='utf8'))
    doc=json.loads((folder/'linear.json').read_text(encoding='utf8'))
    result={}
    def negative(name,fn):
        try:fn()
        except ValueError as e:
            result[name]='rejected: '+str(e)
        else:raise ValueError(name+' was incorrectly accepted')
    stripped=copy.deepcopy(doc)
    del stripped[next(iter(stripped))]
    negative('missing_branch',lambda: prove(main,stripped))
    fake=copy.deepcopy(doc)
    first=next(iter(fake))
    fake[first][0][1]=0
    negative('zero_weight',lambda: prove(main,fake))
    smaller=copy.deepcopy(main)
    del smaller['evidence'][next(iter(smaller['evidence']))]
    negative('lost_bit_witness',lambda: prove(smaller,doc))
    jump=copy.deepcopy(main)
    e=next(e for e in jump['records'] if e['action']=='raise_from_witnesses')
    e['new']+=1
    negative('unjustified_jump',lambda: verify_one(jump,runner()))
    weak=copy.deepcopy(main)
    weak['candidate']['expression']=weak['candidate']['expression'].replace('|','&',1)
    negative('changed_operator',lambda: prove(weak,doc))
    return result
if __name__=='__main__':print(audit(Path(__file__).resolve().parent/'results'))
