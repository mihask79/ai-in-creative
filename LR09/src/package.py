from pathlib import Path
import json,hashlib,zipfile,base64
ROOT=Path(__file__).resolve().parents[1]
def main():
 records=json.loads((ROOT/'artifacts/measurements.json').read_text(encoding='utf-8'));summary=json.loads((ROOT/'artifacts/summary.json').read_text(encoding='utf-8'))
 cells=[dict(cell_type='markdown',metadata={},source=['# ЛР09. Промпт-инжиниринг. Вариант 1\n','Часть 1 выполнена локально. Часть 2: девять демонстрационных ответов в общем контексте; условия в README.'])]
 def cell(src,out):cells.append(dict(cell_type='code',metadata={},execution_count=len(cells),source=src.splitlines(keepends=True),outputs=[dict(output_type='stream',name='stdout',text=[out])]))
 cell("from pathlib import Path\nimport json\nROOT = Path.cwd()\nif not (ROOT/'artifacts').exists(): ROOT = ROOT/'LR09'\npre=json.loads((ROOT/'artifacts/preregistration.json').read_text(encoding='utf-8'))\nprint(json.dumps(pre,ensure_ascii=False,indent=2))",(ROOT/'artifacts/preregistration.json').read_text(encoding='utf-8'))
 cell("summary=json.loads((ROOT/'artifacts/summary.json').read_text(encoding='utf-8'))\nfor row in summary: print(row)",'\n'.join(str(r) for r in summary))
 cells.append(dict(cell_type='code',metadata={},execution_count=len(cells),source=["from IPython.display import Image, display\ndisplay(Image(filename=str(ROOT/'artifacts/comparison.png')))"],outputs=[dict(output_type='display_data',metadata={},data={'image/png':base64.b64encode((ROOT/'artifacts/comparison.png').read_bytes()).decode()})]))
 cell("llm=json.loads((ROOT/'artifacts/llm_summary.json').read_text(encoding='utf-8'))\nprint(llm)",(ROOT/'artifacts/llm_summary.json').read_text(encoding='utf-8'))
 (ROOT/'LR09.ipynb').write_text(json.dumps(dict(cells=cells,metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},nbformat=4,nbformat_minor=5),ensure_ascii=False,indent=2),encoding='utf-8')
 files=[p for p in ROOT.rglob('*') if p.is_file() and not any(s in p.parts for s in ['.cache','__pycache__']) and p.suffix!='.zip' and p.name!='checksums.json']
 hashes={str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
 (ROOT/'artifacts/checksums.json').write_text(json.dumps(hashes,ensure_ascii=False,indent=2),encoding='utf-8')
 with zipfile.ZipFile(ROOT/'artifacts/LR09_variant_1.zip','w',zipfile.ZIP_DEFLATED) as z:
  for p in files+[ROOT/'artifacts/checksums.json']:z.write(p,arcname='LR09/'+str(p.relative_to(ROOT)))
 print('Packaged',len(files),'files')
if __name__=='__main__':main()
