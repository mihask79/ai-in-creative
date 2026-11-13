from pathlib import Path
import sys, json, time, platform, csv
from datetime import datetime
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import lab11_lib as L
import torch, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'artifacts'
def save_json(path,obj): path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
def sheet(x,path,title):
    x=x.detach().cpu().numpy().transpose(0,2,3,1)
    fig,axes=plt.subplots(4,8,figsize=(12,6))
    for ax,im in zip(axes.flat,x): ax.imshow(im); ax.axis('off')
    fig.suptitle(title); fig.tight_layout(); fig.savefig(path,dpi=150); plt.close(fig)
def main():
    a,b=L.settings('z_32_to_8')
    prereg=ROOT/'preregistration.json'
    if not prereg.exists():
        save_json(prereg,dict(recorded_at=datetime.now().astimezone().isoformat(),variant=1,A=a,B=b,
        hypothesis='Размерности 8 достаточно для трех факторов диска: изменение nn_psnr <=0.5 dB, снижение coverage <=0.10, изменение diversity <=0.05.',
        tolerance=dict(nn_psnr=0.5,coverage=0.10,diversity=0.05),seeds=list(range(101,106))))
    save_json(ROOT/'reports/environment.json',dict(python=sys.version,torch=torch.__version__,numpy=np.__version__,platform=platform.platform(),device=L.DEVICE,threads=torch.get_num_threads()))
    X=L.L.dataset('disc')[0]; records=[]
    sheet(L.L.dataset('disc')[1][:32],OUT/'real.png','Real test scenes')
    for seed in range(101,106):
        for mode,cfg in [('A',a),('B',b)]:
            dest=OUT/f'{mode}_{seed}.json'
            if dest.exists(): records.append(json.loads(dest.read_text(encoding='utf-8'))); continue
            started=datetime.now().astimezone().isoformat()
            print(f'START {mode} seed={seed} {started}',flush=True)
            def snapshot(step,G):
                # Fork RNG: monitoring does not change the training random stream.
                with torch.random.fork_rng():
                    sheet(L.sample(G,32,2026),OUT/f'{mode}_step_{step}.png',f'{mode}, seed 101, step {step}')
            t=time.perf_counter()
            G,hist=L.train_gan(X,cfg,seed,snapshots=(100,300,700,1500) if seed==101 else (),on_snapshot=snapshot if seed==101 else None)
            seconds=time.perf_counter()-t
            m=L.metrics(G,'disc',seed)
            # Save after evaluation, because the reference sample uses batch statistics.
            torch.save(G.state_dict(),OUT/f'{mode}_{seed}.pt')
            r=dict(mode=mode,seed=seed,started_at=started,config=cfg,**m,seconds=seconds,hist=hist)
            save_json(dest,r); records.append(r)
            if seed==101: sheet(L.sample(G,32,2026),OUT/f'samples_{mode}.png',f'{mode}, seed 101, z={cfg["z"]}')
            print(f'DONE {mode} seed={seed} {m} seconds={seconds:.2f}',flush=True)
    save_json(OUT/'results.json',records)
    with (OUT/'metrics_by_seed.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=['mode','seed','nn_psnr','coverage','diversity','seconds']);w.writeheader()
        w.writerows({k:r[k] for k in w.fieldnames} for r in records)
    summary=[]
    for key in ['nn_psnr','coverage','diversity','seconds']:
        av=np.array([r[key] for r in records if r['mode']=='A']);bv=np.array([r[key] for r in records if r['mode']=='B'])
        s=av.std(ddof=1);d=bv.mean()-av.mean();tol={'nn_psnr':.5,'coverage':.1,'diversity':.05}.get(key)
        summary.append(dict(metric=key,A=float(av.mean()),s=float(s),B=float(bv.mean()),delta=float(d),ratio=float(abs(d)/s),over_2s=bool(abs(d)>2*s),tolerance=tol,practical=bool(abs(d)>tol) if tol else None))
    save_json(OUT/'summary.json',summary)
    fig,ax=plt.subplots(2,2,figsize=(11,7))
    for r in records:
        if r['seed']!=101:continue
        for axis,k in zip(ax.flat,['lg','ld','d_real','d_fake']):
            axis.plot(np.arange(len(r['hist'][k]))*10+1,r['hist'][k],label=r['mode']);axis.set_title(k);axis.set_xlabel('Step');axis.legend();axis.grid(alpha=.2)
    fig.tight_layout();fig.savefig(OUT/'losses.png',dpi=150);plt.close(fig)
    print(json.dumps(summary,ensure_ascii=False),flush=True)
if __name__=='__main__': main()
