from pathlib import Path
from datetime import datetime, timezone
import json,sys,time,hashlib,platform,statistics,os
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'LR06/src'))
import lab06_lib as L
import torch,numpy as np,transformers,diffusers
A='robotic arm poster';B=A+', flat vector illustration'; TARGET='flat vector illustration'
def save(name,obj): (ROOT/'artifacts'/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
def main():
 torch.set_num_threads(4)
 pre=dict(date=datetime.now(timezone.utc).isoformat(),variant=1,A=A,B=B,target=TARGET,seeds=list(range(101,106)),steps=1,guidance=0,size=512,hypotheses=['clip_target increases by more than 2s and 1 point','clip_subject does not decrease by more than 1 point','edge increases; contrast changes within 10 percent'],tolerances={'clip_target':1,'clip_subject':1,'edge':0.1,'contrast':0.1})
 path=ROOT/'artifacts/preregistration.json'
 if path.exists(): raise RuntimeError('Preregistration exists; preserve original run')
 save('preregistration.json',pre)
 save('environment.json',dict(python=sys.version,torch=torch.__version__,transformers=transformers.__version__,diffusers=diffusers.__version__,numpy=np.__version__,platform=platform.platform(),device='cpu',dtype='float32',threads=4,sd_revision=L.REVISION,sd_weights='fp16 checkpoint cast to float32',clip_revision='32bd64288804d66eefd0ccbe215aa642df71cc41'))
 pipe=L.load_pipe(); L.generate(pipe,0)
 records=[]
 for mode,prompt in [('A',A),('B',B)]:
  for seed in range(101,106):
   t=time.perf_counter()
   img=pipe(prompt=prompt,num_inference_steps=1,guidance_scale=0,height=512,width=512,generator=torch.Generator('cpu').manual_seed(seed)).images[0]
   img.save(ROOT/f'artifacts/{mode}_{seed}.png')
   records.append(dict(mode=mode,seed=seed,edge=L.edge_energy(img),contrast=L.contrast(img),seconds=time.perf_counter()-t))
   save('measurements.json',records);print(mode,seed,records[-1]['seconds'],flush=True)
 del pipe
 from transformers import CLIPModel,CLIPProcessor
 from PIL import Image,ImageDraw
 p=ROOT/'.cache/clip'; model=CLIPModel.from_pretrained(p,local_files_only=True,use_safetensors=True).eval();proc=CLIPProcessor.from_pretrained(p,local_files_only=True)
 for r in records:
  with torch.no_grad():
   inputs=proc(text=[TARGET,A],images=Image.open(ROOT/f"artifacts/{r['mode']}_{r['seed']}.png"),return_tensors='pt',padding=True)
   out=model(**inputs);sims=(torch.nn.functional.normalize(out.image_embeds,dim=-1)@torch.nn.functional.normalize(out.text_embeds,dim=-1).T)[0]*100
  r['clip_target'],r['clip_subject']=map(float,sims)
 save('measurements.json',records)
 summary=[]
 for m in ['clip_target','clip_subject','edge','contrast']:
  a=[r[m] for r in records if r['mode']=='A'];b=[r[m] for r in records if r['mode']=='B'];ma=statistics.mean(a);mb=statistics.mean(b);s=statistics.stdev(a);d=mb-ma;tol=pre['tolerances'][m]*(ma if m in ['edge','contrast'] else 1)
  summary.append(dict(metric=m,A=ma,s=s,B=mb,delta=d,ratio=abs(d)/s if s else None,criterion_2s=abs(d)>2*s,tolerance=tol,practical=abs(d)>tol))
 save('summary.json',summary)
 sheet=Image.new('RGB',(1024,550),'white'); draw=ImageDraw.Draw(sheet)
 for i,mode in enumerate(['A','B']):
  sheet.paste(Image.open(ROOT/f'artifacts/{mode}_101.png'),(i*512,38));draw.text((i*512+12,12),mode+' / seed 101',fill='black')
 sheet.save(ROOT/'artifacts/comparison.png')
 print(json.dumps(summary),flush=True)
if __name__=='__main__': main()
