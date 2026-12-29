"""Recreate all evidence in an empty folder, then compare the checked data."""
from pathlib import Path
from tempfile import TemporaryDirectory
import run
root=Path(__file__).resolve().parent
def replay():
    with TemporaryDirectory() as tmp:
        target=Path(tmp)/'results'
        run.launch(target)
        def contents(base):
            return {p.relative_to(base):p.read_bytes() for p in base.rglob('*') if p.is_file()}
        reference=contents(root/'results')
        fresh=contents(target)
        if reference!=fresh:
            raise ValueError('Different artifacts: '+str([str(p) for p in reference.keys() | fresh.keys()
                                                       if reference.get(p)!=fresh.get(p)]))
        print(len(fresh),'files reproduced byte for byte.')
if __name__=='__main__':replay()
