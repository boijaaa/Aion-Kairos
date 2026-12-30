from study import *
from collections import Counter
def rows(name):
    with (D/name).open() as f:return list(csv.DictReader(f))
def check():
    final=rows('final.csv');steps=rows('steps.csv')
    assert len(final)==200 and len(steps)==4200
    def independent(e,bank,g):
        x=e.read((g[:3],g[3:6]),bank)
        if g[6]==2:return x[:,0:1]
        if g[6]==1:return np.hstack((x,x*x))
        return x
    summary=[];cases=[]
    for scene in SCENES:
        selected=[a for a in final if a['scene']==scene]
        flags=[];delays=[];counts=[];edits=[]
        for r in selected:
            i=int(r['id']);t0=int(r['switch'])
            z=[a for a in steps if a['scene']==scene and int(a['id'])==i]
            before=[a for a in steps if a['scene']=='stable' and int(a['id'])==i]
            assert all(a['new']==b['new'] and a['validation']==b['validation'] for a,b in zip(z[:t0],before[:t0]))
            assert all((float(a['expected'])>.001)==bool(int(a['probe'])) for a in z)
            base=ast.literal_eval(r['start']);end=ast.literal_eval(r['end'])
            bank,task=conditions(i,scene)
            tr,ev=Environment(980000+i,2048),Environment(970000+i,2048)
            def test(g):
                x=independent(tr,bank,g)
                reg=np.diag([0]+[(.001,.1,1.,10.)[g[7]]**.5]*x.shape[1])
                design=np.vstack((np.column_stack((np.ones(len(x)),x)),reg))
                y=np.vstack((tr.future[task],np.zeros((len(reg),4))))
                b=np.linalg.lstsq(design,y,rcond=None)[0]
                v=np.clip(independent(ev,bank,g)@b[1:]+b[0],0,1)
                return np.mean((v-ev.future[task])**2)
            for key,g in [('refit',base),('adaptive',end),('revert_view',base[:6]+end[6:]),('view_only',end[:6]+base[6:]),('bare',base[:6]+(2,1))]:
                assert abs(test(g)-float(r[key]))<1e-10
            window=z[t0:]
            probes=[j+1 for j,a in enumerate(window) if int(a['probe'])]
            changes=[j+1 for j,a in enumerate(window) if int(a['obs_edit'])]
            if probes:delays.append(probes[0])
            if changes:edits.append(changes[0])
            gain=1-float(r['adaptive'])/float(r['refit'])
            restored=1-float(r['adaptive'])/float(r['revert_view'])
            prior=ast.literal_eval(window[0]['old'])
            local=test(prior[:6]+end[6:])
            repaired=bool(changes) and gain>=.05 and restored>=.05 and float(r['adaptive'])<=.95*local
            flags.append([bool(probes),bool(changes),gain>=.05,restored>=.05,repaired,gain<=-.05,prior[:6]==base[:6]])
            counts.append([len(probes),len(window)])
            cases.append([scene,i,probes[0] if probes else '',changes[0] if changes else '',len(probes),len(window),gain,restored,local,int(repaired)])
        m=[np.mean([float(r[k]) for r in selected]) for k in ['frozen','refit','adaptive','revert_view','view_only','bare']]
        n,l=np.sum(counts,axis=0)
        out=[scene,*np.sum(flags,axis=0),n,l,np.median(delays) if delays else '',np.median(edits) if edits else '',*m]
        print(','.join(str(round(float(x),6)) if isinstance(x,np.floating) else str(x) for x in out));summary.append(out)
    save('summary.csv','scene probe edit gain5 revert5 repair harm5 pre_same probes batches delay change frozen refit adaptive revert_view view_only bare',summary)
    save('cases.csv','scene id first_probe first_edit probes batches gain revert_gain pre_view_loss repaired',cases)
if __name__=='__main__':check()
