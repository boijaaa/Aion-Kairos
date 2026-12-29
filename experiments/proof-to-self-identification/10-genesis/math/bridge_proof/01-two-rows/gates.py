"""Construct a lower-bound certificate by finding essential input bits."""
from discover import ROOT,require,sheet,encode
import csv,json,argparse,ast
from pathlib import Path

def certify(out):
    summary=json.loads((out/'search.json').read_text(encoding='utf-8'))
    rows=[]
    for name,job in (('opt','opt4'),('all','all5')):
        with (out/(name+'_patterns.csv')).open(encoding='utf-8') as f:
            bank={int(r['code']):r for r in csv.DictReader(f)}
        found=0
        for i in range(8):
            for p,r in bank.items():
                q=p^(1<<i)
                if r['label']=='1' and q in bank and bank[q]['label']=='0':
                    record=dict(task=name,bit=i,feature=summary['features'][i])
                    for a,code in (('yes',p),('no',q)):
                        b=bank[code]
                        h=ast.literal_eval(b['h'])
                        k,j=int(b['k']),int(b['j'])
                        require(encode(h,k,j)==code and int(int(b['C'])-int(b['D'])>=j)==int(b['label']),b)
                        record.update({a+'_'+s:b[s] for s in ['code','h','k','j','D','C']})
                    rows.append(record)
                    found+=1
                    break
        upper=summary[job]['models'][0]
        require(upper['gates']==found-1==upper['expression'].count('|')+upper['expression'].count('&'),name)
        print(name,'essential bits',found,'minimum binary gates',found-1)
    sheet(out/'essential.csv',rows)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=ROOT/'results')
    certify(p.parse_args().out)
