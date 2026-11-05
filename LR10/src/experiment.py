"""Variant 1, real sequential CPU inference; model/CLIP caches stay local."""
from pathlib import Path
import sys,json,time,gc,platform,statistics,csv,random,hashlib
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'LR06/src'))
import lab06_lib as L
import torch,numpy as np,diffusers,transformers
from PIL import Image,ImageDraw
from diffusers import DiffusionPipeline
def save(name,obj): (ROOT/'artifacts'/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
def main():
 torch.set_num_threads(4)
 pre=dict(date=datetime.now(timezone.utc).isoformat(),variant=1,prompt=L.PROMPT,seeds=list(range(101,106)),hypotheses=['H1: LCM clip_brief exceeds Turbo by >2s and >1 point','H2: LCM/Turbo seconds >=1.5','H3: abs(delta clip_text)<=1','H4: edge and contrast differ <=10%','H5: LCM chosen in >=3 blind pairs'],tolerances={'clip_brief':1,'clip_text':1,'edge':0.1,'contrast':0.1,'seconds_ratio':1.5},note='Hypotheses replicate the assignment; its demonstration results were seen before this independent run.')
 if (ROOT/'artifacts/preregistration.json').exists():raise RuntimeError('Preserve previous run; use a new output folder')
 save('preregistration.json',pre)
 save('environment.json',dict(date=pre['date'],python=sys.version,torch=torch.__version__,numpy=np.__version__,diffusers=diffusers.__version__,transformers=transformers.__version__,platform=platform.platform(),processor=platform.processor(),threads=4,device='cpu',dtype='float32',turbo_revision=L.REVISION,turbo_weights='fp16 checkpoint cast to float32 (local LR05 cache)',lcm_revision='a85df6a8bd976cdd08b4fd8f3b73f229c9e54df5',lcm_weights='original float32 safetensors',clip_revision='32bd64288804d66eefd0ccbe215aa642df71cc41',config={'turbo':{'steps':1,'guidance':0.,'size':512},'lcm':{'steps':4,'guidance':8.,'size':512}}))
 records=[]; schedulers={}
 for key in ['turbo','lcm']:
  if key=='turbo':pipe=L.load_pipe()
  else:
   print('Waiting for verified LCM download',flush=True)
   deadline=time.monotonic()+3600
   while not (ROOT/'configs/lcm_checksums.json').exists():
    if time.monotonic()>deadline:raise TimeoutError('LCM download not ready')
    time.sleep(2)
   pipe=DiffusionPipeline.from_pretrained(ROOT/'.cache/lcm',torch_dtype=torch.float32,use_safetensors=True,safety_checker=None,requires_safety_checker=False,local_files_only=True);pipe.set_progress_bar_config(disable=True)
  schedulers[key]=dict(name=type(pipe.scheduler).__name__,config=dict(pipe.scheduler.config))
  steps,guidance=(1,0.) if key=='turbo' else (4,8.)
  def generate(seed):return pipe(prompt=L.PROMPT,num_inference_steps=steps,guidance_scale=guidance,height=512,width=512,generator=torch.Generator('cpu').manual_seed(seed)).images[0]
  generate(0)
  for seed in range(101,106):
   t=time.perf_counter();im=generate(seed);dt=time.perf_counter()-t
   im.save(ROOT/f'artifacts/{key}_{seed}.png')
   small=im.resize((256,256));records.append(dict(model=key,seed=seed,seconds=dt,edge=L.edge_energy(small),contrast=L.contrast(small)))
   save('measurements.json',records);print(key,seed,dt,flush=True)
  del pipe;gc.collect()
 save('schedulers.json',schedulers)
 from transformers import CLIPModel,CLIPProcessor
 path=ROOT.parent/'LR09/.cache/clip'
 clip=CLIPModel.from_pretrained(path,local_files_only=True,use_safetensors=True).eval();proc=CLIPProcessor.from_pretrained(path,local_files_only=True)
 for r in records:
  with torch.no_grad():
   inputs=proc(text=[L.PROMPT,'written text and letters'],images=Image.open(ROOT/f"artifacts/{r['model']}_{r['seed']}.png"),return_tensors='pt',padding=True,truncation=True,max_length=77)
   o=clip(**inputs);v=(torch.nn.functional.normalize(o.image_embeds,dim=-1)@torch.nn.functional.normalize(o.text_embeds,dim=-1).T)[0]*100
   r['clip_brief'],r['clip_text']=map(float,v)
 save('measurements.json',records)
 summary=[]
 for m in ['clip_brief','clip_text','edge','contrast','seconds']:
  a=[r[m] for r in records if r['model']=='turbo'];b=[r[m] for r in records if r['model']=='lcm'];ma=statistics.mean(a);mb=statistics.mean(b);s=statistics.stdev(a);d=mb-ma
  tol=1 if m.startswith('clip') else .1*ma
  practical=max(ma,mb)/min(ma,mb)>=1.5 if m=='seconds' else abs(d)>tol
  summary.append(dict(metric=m,A=ma,s=s,B=mb,delta=d,ratio=abs(d)/s if s else None,criterion_2s=abs(d)>2*s,practical=practical,B_over_A=mb/ma))
 save('summary.json',summary)
 with (ROOT/'artifacts/measurements.csv').open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
 rnd=random.Random(1);keymap={};thumbs=[]
 for seed in range(101,106):
  left,right=('turbo','lcm') if rnd.random()<.5 else ('lcm','turbo');keymap[str(seed)]=left
  sheet=Image.new('RGB',(780,410),'white');draw=ImageDraw.Draw(sheet);draw.text((10,5),f'Seed {seed}: LEFT / RIGHT',fill='black')
  for model,x in [(left,0),(right,396)]:sheet.paste(Image.open(ROOT/f'artifacts/{model}_{seed}.png').resize((384,384)),(x,25))
  sheet.save(ROOT/f'artifacts/blind_{seed}.png');thumbs.append(sheet)
 save('blind_key.json',keymap)
 contact=Image.new('RGB',(780,410*5),'white')
 for i,sheet in enumerate(thumbs):contact.paste(sheet,(0,i*410))
 contact.save(ROOT/'artifacts/blind_contact.png')
 sheet=Image.new('RGB',(1024,542),'white');draw=ImageDraw.Draw(sheet)
 for model,x in [('turbo',0),('lcm',512)]:sheet.paste(Image.open(ROOT/f'artifacts/{model}_101.png'),(x,30));draw.text((x+10,8),model+' / seed 101',fill='black')
 sheet.save(ROOT/'artifacts/comparison.png')
 print('DONE',flush=True)
if __name__=='__main__':main()
