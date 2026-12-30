from mixed import *
score=get_score()
r=grouped(score,4000,np.random.default_rng(4106))
np.save('balanced.npy',r)
with open('05.csv') as f:
    cuts={row['design']:float(row['cut']) for row in csv.DictReader(f)}
rows=[]
for label,(a,b) in zip(['all','two'],r):
    c=cuts[label]
    rows.append([label,c,len(a),(a>c).sum(),(b>c).sum(),np.quantile(a,.95),np.median(b)])
write(6,'design cut repetitions false_positive true_positive null_95 median_help',rows)
