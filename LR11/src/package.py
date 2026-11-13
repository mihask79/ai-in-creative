from pathlib import Path
import hashlib,zipfile
R=Path(__file__).resolve().parents[1]
files=sorted(p for p in R.rglob('*') if p.is_file() and not any(x in p.relative_to(R).parts for x in ['.venv','.cache','__pycache__']) and p.name not in ['SHA256SUMS.txt','LR11_variant_1.zip'])
(R/'artifacts/SHA256SUMS.txt').write_text('\n'.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(R).as_posix() for p in files)+'\n',encoding='utf-8')
with zipfile.ZipFile(R/'artifacts/LR11_variant_1.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in files+[R/'artifacts/SHA256SUMS.txt']:z.write(p,'LR11/'+p.relative_to(R).as_posix())
print('Packaged',len(files)+1,'files')
