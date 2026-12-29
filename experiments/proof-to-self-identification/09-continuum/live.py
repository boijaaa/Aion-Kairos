"""Broadcast each mathematical candidate immediately. No training reads a later candidate."""
from pathlib import Path
import multiprocessing as mp
import sys,tempfile,traceback

def child(pipe,jobs):
    from run import roll
    try:
        sessions=[roll(j) for j in jobs]
        for s in sessions:next(s)
        for t in range(jobs[0][2]):
            candidate=pipe.recv()
            results=[s.send(candidate) for s in sessions]
            pipe.send(None if results[0] is None else results)
    except Exception:
        pipe.send(traceback.format_exc())
    finally:
        pipe.close()

def execute(jobs,workers,rounds):
    from apparatus import proof
    ctx=mp.get_context('spawn')
    count=min(len(jobs),workers)
    assemblies=[];pipes=[];out=[None]*len(jobs)
    for wid in range(count):
        a,b=ctx.Pipe()
        p=ctx.Process(target=child,args=(b,jobs[wid::count]))
        p.start();pipes.append(a);assemblies.append(p);b.close()
    sys.path.insert(0,str(Path(__file__).resolve().parent/'bridge_proof'))
    import generate as g
    records=[];current=None;t=0
    def dispatch(item):
        nonlocal t
        if t>=rounds:return
        for pipe in pipes:pipe.send(item)
        for wid,pipe in enumerate(pipes):
            data=pipe.recv()
            if isinstance(data,str):raise RuntimeError(data)
            if data is not None:out[wid::count]=data
        t+=1
        if t%5==0 or t==rounds:print('step',t,'of',rounds,flush=True)
    def report(event):
        nonlocal current
        records.append(event)
        if event['action'] in ('open','split','neighbor','counterexample'):
            # Reconstruct from the prefix only. Never inspect a future label.
            current=g.trajectory(dict(records=records,status='active'))[-1]
            dispatch(current)
    try:
        with tempfile.TemporaryDirectory() as d:
            tmp=Path(d)
            g.first(tmp)
            run,stats,dist,codes=g.second(tmp,report)
            report0=g.collect(tmp,run,stats,dist,codes)
            if g.encode(report0)!=g.encode(proof):raise ValueError('live proof vs independent record')
            current=g.trajectory(run)[-1]
            print('verified mathematical certificate',flush=True)
            while t<rounds:dispatch(current)
    finally:
        for pipe in pipes:pipe.close()
        for p in assemblies:p.join()
    if any(x is None for x in out):raise ValueError('incomplete')
    return out
