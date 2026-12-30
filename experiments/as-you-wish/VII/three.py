"""Repeat with the three changed conditions only."""
from run import *
def only(data):
    x,y=data
    return x[y!=0],y[y!=0]
def main():
    with (D/'calibration.csv').open() as f:calibration=list(csv.DictReader(f))
    results=[]
    for w in (64,128):
        q=sum(int(r['correct']) for r in calibration if int(r['width'])==w)/80000
        train,_=only(generate(q,600,7100+w))
        cal=only(generate(q,200,8100+w))
        test=only(generate(q,500,9100+w))
        for view in ('MC','MCRA'):
            rec,*_=evaluate(w,view,train,cal,test)
            results.append(rec)
    save('three.csv','width view clusters accuracy ARI same world memory self',results)
if __name__=='__main__':main()
