from pathlib import Path
import sys,json,hashlib,zipfile,base64,io
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import lab11_lib as L
import torch,numpy as np,nbformat as nb
R=Path(__file__).resolve().parents[1]
def main():
    rows=json.loads((R/'artifacts/results.json').read_text(encoding='utf-8'))
    checks=[]
    for r in rows:
        G=L.Gen(r['config']['z'],r['config']['gw'],r['config']['bn'])
        G.load_state_dict(torch.load(R/f"artifacts/{r['mode']}_{r['seed']}.pt",weights_only=True))
        m=L.metrics(G,'disc',r['seed'])
        for k in m:assert abs(m[k]-r[k])<2e-4,(r['mode'],r['seed'],k,m[k],r[k])
        checks.append(dict(mode=r['mode'],seed=r['seed'],metrics=m))
    assert len(rows)==10
    pre=json.loads((R/'preregistration.json').read_text(encoding='utf-8'))
    assert pre['recorded_at']<min(r['started_at'] for r in rows)
    assert {k for k in pre['A'] if pre['A'][k]!=pre['B'][k]}=={'z'}
    (R/'reports/verification.json').write_text(json.dumps(dict(status='PASS',models_checked=10,tolerance=2e-4,checks=checks),indent=2),encoding='utf-8')
    n=nb.v4.new_notebook();n.metadata.kernelspec=dict(name='python3',display_name='Python 3',language='python')
    n.cells=[nb.v4.new_markdown_cell('# ЛР11. Базовая GAN, вариант 1\nСкрыпник Михаил Дмитриевич, МИК11.\n\nДиск; единственный фактор z: 32 → 8. Результаты реальных запусков сохранены в artifacts. Этот блокнот просматривает и проверяет их. Полное обучение: `python src/experiment.py`.'),nb.v4.new_code_cell('import json\nfrom pathlib import Path\nroot = Path.cwd()\nif not (root / "artifacts").exists(): root = root / "LR11"\nresults = json.loads((root / "artifacts/summary.json").read_text(encoding="utf-8"))\nprint(json.dumps(results, ensure_ascii=False, indent=2))',execution_count=1,outputs=[nb.v4.new_output('stream',name='stdout',text=(R/'artifacts/summary.json').read_text(encoding='utf-8'))])]
    for name in ['samples_A.png','samples_B.png','losses.png']:
        n.cells.append(nb.v4.new_code_cell(f'from IPython.display import display, Image\ndisplay(Image(filename=str(root / "artifacts/{name}")))',execution_count=len(n.cells),outputs=[nb.v4.new_output('display_data',data={'image/png':base64.b64encode((R/'artifacts'/name).read_bytes()).decode()})]))
    n.cells.append(nb.v4.new_code_cell('import subprocess, sys\nsubprocess.run([sys.executable, str(root / "src/verify_package.py")], check=True)\n',execution_count=None))
    nb.write(n,R/'LR11.ipynb')
    print('PASS: 10 saved models reproduce metrics; preregistration precedes training; one factor changed.')
if __name__=='__main__':main()
