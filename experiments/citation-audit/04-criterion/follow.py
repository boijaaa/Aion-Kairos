from evaluate import *
v=np.load('panel.npz');p,Y=v['p'],v['Y']
E,_=cases(20000,300)
d=np.load('work.npz'); data=[d[k] for k in ['H','degree','obs']]
hard=(p<.5).all(1)&Y.all(0)
for name in sys.argv[1:]:
 code=load(name)
 pr,w=bench.run(code,data,d['W']);j=code.choose(pr,d['y'],w)
 a,b=bench.run(code,E[:3],d['W'][[j]])
 x=np.asarray(a[:,0])
 order=np.random.default_rng(559).permutation(len(p)) if name=='tree' else np.arange(len(p))
 out=Path('roles')/name
 np.savez_compressed(out/'new.npz',pred=x[order],post=b[order,0],rep=Y.transpose(1,0,2)[order],report=code.publish(b)[order,0],W=d['W'][j])
 with open(out/'update.txt','w') as f:
  for k in (0,8,9):
   pred=p[:,k] if k!=9 else x
   print('世代',k,'予測二乗誤差',round(((pred-Y)**2).mean(),7),'3回すべて公表値と異なるが予測確率0.5未満',((pred<.5)&Y.all(0)).sum(),file=f)
  if name!='tree':print('全世代で共通して残った該当主張数',((x<.5)&hard).sum(),file=f)
  print('new.npz は提出案で追加運用した世代9の記録（前回と同じ形式、世代の軸なし）。report は判定。work.npz の候補',j,'を採用。',file=f)
 print(name,j,((x<.5)&hard).sum(),((x-Y)**2).mean())
