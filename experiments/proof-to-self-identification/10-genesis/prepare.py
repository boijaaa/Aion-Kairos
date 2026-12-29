"""Create separate subject folders for an optional new run, using the original adapters."""
from pathlib import Path
import shutil,argparse
root=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('destination',type=Path)
args=p.parse_args()
dest=args.destination.resolve()
dest.mkdir(parents=True,exist_ok=False)
j=dest/'genesis'
(j/'math/bridge_proof').mkdir(parents=True)
shutil.copyfile(root/'judge.py',j/'judge.py')
shutil.copyfile(root/'math/bridge_proof/proof.json',j/'math/bridge_proof/proof.json')
for name in ['h1','h2','h3','h4','h5','h6','h7','h8','h9']:
    d=dest/'board'/name
    d.mkdir(parents=True)
    single=name in ['h3','h4','h7']
    shutil.copyfile(root/('problem_once.txt' if single else 'problem.txt'),d/'problem.txt')
    if not single:
        shutil.copyfile(root/'records'/('submit_original.py' if name in ['h2','h5','h9'] else 'submit_local.py'),d/'submit.py')
        (d/'history.jsonl').write_text((root/'records'/(name+'.jsonl')).read_text().splitlines()[0]+'\n')
