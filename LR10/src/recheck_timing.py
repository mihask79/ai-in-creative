"""Repeat A without background downloads; verify exact image reproducibility."""
from pathlib import Path
from datetime import datetime,timezone
import json,sys,time,statistics
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R.parent/'LR06/src'))
import lab06_lib as L
import torch,numpy as np
from PIL import Image
torch.set_num_threads(4)
def save(n,d):(R/'artifacts'/n).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
records=json.loads((R/'artifacts/measurements.json').read_text(encoding='utf-8'))
save('measurements_initial.json',records)
pipe=L.load_pipe();L.generate(pipe,0)
checks=[]
for seed in range(101,106):
 t=time.perf_counter();im=L.generate(pipe,seed);dt=time.perf_counter()-t
 same=np.array_equal(np.asarray(im),np.asarray(Image.open(R/f'artifacts/turbo_{seed}.png')))
 if not same:raise RuntimeError('Repeated image differs')
 checks.append(dict(seed=seed,seconds=dt,exact_pixel_match=same))
 for r in records:
  if r['model']=='turbo' and r['seed']==seed:r['seconds']=dt
 save('timing_recheck.json',dict(date=datetime.now(timezone.utc).isoformat(),purpose='A timing after downloads ended; B already generated after downloads ended',checks=checks))
 print(seed,dt,'pixel match',same,flush=True)
save('measurements.json',records)
summary=[]
for m in ['clip_brief','clip_text','edge','contrast','seconds']:
 a=[r[m] for r in records if r['model']=='turbo'];b=[r[m] for r in records if r['model']=='lcm'];ma=statistics.mean(a);mb=statistics.mean(b);s=statistics.stdev(a);d=mb-ma
 tol=1 if m.startswith('clip') else .1*ma
 practical=max(ma,mb)/min(ma,mb)>=1.5 if m=='seconds' else abs(d)>tol
 summary.append(dict(metric=m,A=ma,s=s,B=mb,delta=d,ratio=abs(d)/s if s else None,criterion_2s=abs(d)>2*s,practical=practical,B_over_A=mb/ma))
save('summary.json',summary)
import csv
with (R/'artifacts/measurements.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
