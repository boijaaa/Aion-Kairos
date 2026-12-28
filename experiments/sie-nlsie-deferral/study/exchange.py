from pathlib import Path
import hashlib
for k in [*range(10,26,2),*range(30,38,2)]:
    d=[Path('records')/(('u' if k<30 else 'v')+str(i)) for i in [k,k+1]]
    if not all((r/'r2').exists() and (r/'r2').stat().st_size for r in d): continue
    for r,j in zip(d,d[::-1]):
        if not (r/'peer').exists():
            (r/'peer').write_bytes((j/'r2').read_bytes())
            (r/'fix.sha256').write_text(''.join(hashlib.sha256((r/n).read_bytes()).hexdigest()+'  '+n+'\n' for n in ((['r0'] if k>=30 else [])+['r1','r2','peer'])))
        assert (r/'peer').read_bytes()==(j/'r2').read_bytes()
    print(k,*['done' if (r/'r3').exists() else 'ready' for r in d])
