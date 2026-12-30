"""Recount headline results from the published runs with Python's standard library."""
import csv
import io
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent

def read(folder, name):
    with ZipFile(next((ROOT / folder).glob("*.zip"))) as z:
        assert z.testzip() is None
        for path in z.namelist():
            file = ROOT / folder / path
            if file.is_file() and file.name != 'README.md':
                assert file.read_bytes() == z.read(path), file
        return list(csv.DictReader(io.StringIO(z.read(name).decode())))

def total(rows, *fields):
    return tuple(sum(int(row[k]) for row in rows) for k in fields)

def check():
    if not __debug__:
        raise SystemExit("Checks require assertions. Disable -O.")
    data = read("01-citation", "results.csv")
    assert len(data) == 8100
    for method, kept in [('graph', 26677), ('whole', 9327)]:
        rows = [r for r in data if (r['n'],r['input'],r['method'])==('1','dense',method)]
        assert len(rows)==300
        assert total(rows,'exact_paper','valid','kept','invalid','removed')==(217,26678,kept,1942,1897)
    data = read("02-active", "runs.csv")
    assert len(data)==18000
    for method, hits in [('active',152),('random',42),('cited',50),('fixed',31)]:
        rows=[r for r in data if (r['n'],r['method'],r['budget'])==('1',method,'12')]
        assert len(rows)==300 and total(rows,'hit')==(hits,)
        if method=='active':
            assert sum(r['visited']=='0' and r['hit']=='1' for r in rows)==37
    data = read("03-method", "results.csv")
    assert len(data)==13500
    for mode,budget,hits in [('learned',12,72),('active',12,151),('learned',24,162),('random',24,82)]:
        rows=[r for r in data if (r['roots'],r['mode'],r['budget'])==('1',mode,str(budget))]
        assert len(rows)==300 and total(rows,'hit')==(hits,)
    data = read("04-criterion", "results.csv")
    assert len(data)==1440
    for method,hits in [('original',350),('sky-choice',354),('sky_2-choice',352),('ocean_2-choice',338),
                        ('sky_2-all',1153),('sky_2-oldrule',1162),('ocean_2-all',1059),('ocean_2-oldrule',1056)]:
        rows=[r for r in data if r['method']==method and r['roots']=='1']
        assert len(rows)==24 and total(rows,'hits')==(hits,)
    assert total([r for r in data if r['method']=='sky_2-all' and r['roots']=='0'],'wrong')==(35,)
    print('Four archives and published counts verified.')

if __name__=='__main__':
    check()
