from pathlib import Path
import json,hashlib,zipfile
R=Path(__file__).resolve().parents[1]
files=[p for folder in ['src','reports','assignment','configs','artifacts'] for p in (R/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and 'pdf_review' not in p.parts and p.suffix!='.zip' and p.name!='checksums.json']+[R/'README.md',R/'journal.md']
checks={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
(R/'artifacts/checksums.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
with zipfile.ZipFile(R/'artifacts/LR10_variant_1.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in files+[R/'artifacts/checksums.json']:z.write(p,'LR10/'+str(p.relative_to(R)))
 z.write(R.parent/'LR06/src/lab06_lib.py','LR06/src/lab06_lib.py')
print('Packaged',len(files),'files')
