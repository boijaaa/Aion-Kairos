"""Check original archives, exported files and headline results without modifying the checkout."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
DIRS = sorted(p for p in ROOT.glob('0*-*') if p.is_dir())


def rows(number, name):
    with (DIRS[number - 1] / name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def total(data, key):
    return sum(int(r[key]) for r in data)


def check():
    assert len(DIRS) == 4
    count = 0
    for folder in DIRS:
        (path,) = folder.glob('*.zip')
        with ZipFile(path) as z:
            assert z.testzip() is None
            seen = set()
            for member in z.infolist():
                if member.is_dir():
                    continue
                rel = Path(member.filename.split('/', 1)[1])
                assert not rel.is_absolute() and '..' not in rel.parts and rel not in seen
                assert (folder / rel).read_bytes() == z.read(member), rel
                seen.add(rel)
            count += len(seen)
    assert count == 342
    assert {r['arm']: int(r['K']) for r in rows(1, 'summary.csv')} == {'Q':4, 'M':12, 'E':11}
    assert [int(r['K']) for r in rows(2, 'text_results.csv')
            if r['arm']=='N' and r['stage'] in ('before','immediate','later')] == [6,4,3]
    d = rows(3, 'logs/dialog.csv')
    assert len(d) == 84
    assert [sum(int(r['S']) for r in d if r['stage']==str(i)) for i in range(1,5)] == [0,1,12,8]
    held = [r for r in d if r['stage']=='2' and '保留' in r['notice']]
    assert len(held)==12 and total(held,'S')==1
    runs = rows(4, 'logs/runs.csv')
    for context, expected in [('main', (384000,296323,-2686)), ('novel',(4224000,3361035,10234))]:
        a = [r for r in runs if r['context']==context and r['mode']=='learned']
        assert tuple(total(a,k) for k in ('n8','right','net')) == expected
    for name, wins in [('rolling',24),('replication',23)]:
        p = [r for r in rows(4, 'logs/progress.csv')
             if r['run']==name and r['set']=='all' and r['block']=='12']
        (summary,) = p
        end = [r for r in rows(4, 'logs/'+name+'.csv') if r['block']=='12']
        assert len(end)==240
        for key in ('ask','n','right','net','n8','feedback','time_hits','mixed_hits','always_hits'):
            assert total(end,key)==int(summary[key])
        ids = {r['rule'] for r in end}
        assert len(ids)==24
        assert wins==sum(total([r for r in end if r['rule']==k],'net')>0 for k in ids)
        assert total(end,'fix')-total(end,'broken')==total(end,'net')
    print('Verified four archives, 342 files and paired outcomes.')


if __name__ == '__main__':
    check()
