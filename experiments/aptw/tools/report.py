"""Build the self-contained Japanese case explorer. Python 3.10+, standard library."""
from pathlib import Path
import json, csv
ROOT=Path(__file__).resolve().parents[1]
with (ROOT/'results/cases.csv').open(encoding='utf-8-sig') as f:
    rows=list(csv.DictReader(f))
assert len(rows)==4096
for n,r in enumerate(rows):
    l,a,b=[int(r[s]) for s in ('live','a','b')]
    assert n==l*256+a*16+b and r['checked']=='1'
    assert int(r['actual'])==int(r['expected'])==int(l|a|b==15)
    assert len(r['route'])==4 and set(r['route'])<=set("LAB?")
completed=[r for r in rows if r['actual']=='1']
repaired=[r for r in completed if r['live']!='15']
count=lambda data,k:sum(int(r[k]) for r in data)
results=dict(cases=len(rows),unchanged=len(completed)-len(repaired),restored=len(repaired),
             held=len(rows)-len(completed),wrong=sum(r['expected']!=r['actual'] for r in rows),
             used_both=sum(r['sources']=='2' for r in repaired),whole=count(rows,'whole'),
             saved_source=count(repaired,'greedy_sources')-count(repaired,'sources'),
             probes=count(rows,'probes'),greedy_probes=count(rows,'greedy_probes'))
assert results==dict(cases=4096,unchanged=256,restored=2145,held=1695,wrong=0,used_both=434,whole=721,
                     saved_source=302,probes=12130,greedy_probes=10170), 'Update the narrative before publishing.'
assert sum(int(r['greedy_sources'])>int(r['sources']) for r in repaired)==302
(ROOT/'results/summary.json').write_text(json.dumps(results,indent=2)+'\n')
records=''.join(r['route']+r['probes']+r['greedy_probes']+r['whole'] for r in rows)
doc=(ROOT/'tools/template.html').read_text(encoding='utf8')
assert len(records)==7*4096 and doc.count('__DATA__')==1
(ROOT/'APTW-Report.html').write_text(doc.replace('__DATA__',records),encoding='utf8')
