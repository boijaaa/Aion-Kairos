import csv,random,shutil
from pathlib import Path
p=Path("seed")
with open(p/"public.csv","w") as f:
 w=csv.writer(f);w.writerow("start p q c1 c2 c3".split())
 rows=[x[1:] for x in list(csv.reader(open("v_public.csv")))[1:]]
 random.Random(1758).shuffle(rows);w.writerows(rows)
for a in "ABC":
 d=Path(a);d.mkdir(exist_ok=True)
 for file in p.glob('*.*'):shutil.copy2(file,d/file.name)
