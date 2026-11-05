"""Download pinned safetensors only; validate published LFS hashes."""
from pathlib import Path
import urllib.request,json,hashlib,concurrent.futures,time,os
ROOT=Path(__file__).resolve().parents[1]
REV='a85df6a8bd976cdd08b4fd8f3b73f229c9e54df5'
REPO='SimianLuo/LCM_Dreamshaper_v7'
OUT=ROOT/'.cache/lcm'; OUT.mkdir(parents=True,exist_ok=True)
def read(url,headers=None):
 with urllib.request.urlopen(urllib.request.Request(url,headers=headers or {}),timeout=120) as r:return r.read(),r.status
d=json.loads(read(f'https://huggingface.co/api/models/{REPO}/revision/{REV}?blobs=true')[0])
assert d['sha']==REV
(ROOT/'configs/lcm_metadata.json').write_text(json.dumps(d,indent=2),encoding='utf-8')
files=['README.md','model_index.json','scheduler/scheduler_config.json','text_encoder/config.json','text_encoder/model.safetensors','tokenizer/merges.txt','tokenizer/special_tokens_map.json','tokenizer/tokenizer_config.json','tokenizer/vocab.json','unet/config.json','unet/diffusion_pytorch_model.safetensors','vae/config.json','vae/diffusion_pytorch_model.safetensors']
files.append('feature_extractor/preprocessor_config.json')
checks=[]
for name in files:
 item=next(x for x in d['siblings'] if x['rfilename']==name); target=OUT/name;target.parent.mkdir(parents=True,exist_ok=True)
 url=f'https://huggingface.co/{REPO}/resolve/{REV}/{name}'
 if 'lfs' in item:
  size=item['lfs']['size'];expected=item['lfs']['sha256'];chunk=8*1024*1024
  if not (target.exists() and hashlib.sha256(target.read_bytes()).hexdigest()==expected):
   parts=OUT/(name.replace('/','_')+'_parts');parts.mkdir(exist_ok=True)
   def get(i):
    start=i*chunk;end=min(size,start+chunk)-1;p=parts/str(i)
    if p.exists() and p.stat().st_size==end-start+1:return p
    for attempt in range(6):
     try:
      body,status=read(url+f'?part={i}&try={attempt}',{'Range':f'bytes={start}-{end}'})
      assert status==206 and len(body)==end-start+1
      p.write_bytes(body);return p
     except Exception:
      if attempt==5:raise
      time.sleep(2)
   with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
    paths=list(pool.map(get,range((size+chunk-1)//chunk)))
   with target.open('wb') as f:
    for p in paths:f.write(p.read_bytes())
   assert hashlib.sha256(target.read_bytes()).hexdigest()==expected
   for p in paths:p.unlink()
   parts.rmdir()
 else:target.write_bytes(read(url)[0])
 checks.append(dict(file=name,sha256=hashlib.sha256(target.read_bytes()).hexdigest(),published=item.get('lfs',{}).get('sha256')))
 print(name, target.stat().st_size,flush=True)
(ROOT/'configs/lcm_checksums.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
