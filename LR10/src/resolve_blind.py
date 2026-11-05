"""Run only after recording blind_choices.json without reading the key."""
from pathlib import Path
import json
from datetime import datetime,timezone
R=Path(__file__).resolve().parents[1]
def load(n):return json.loads((R/'artifacts'/n).read_text(encoding='utf-8'))
choices=load('blind_choices.json')
key=load('blind_key.json')
rows=[];wins={'turbo':0,'lcm':0}
for row in choices['rows']:
 left=key[str(row['seed'])];right='lcm' if left=='turbo' else 'turbo'
 winner=left if row['choice']=='левое' else right
 rows.append(dict(**row,winner=winner));wins[winner]+=1
result=dict(date=datetime.now(timezone.utc).isoformat(),rows=rows,wins=wins,visual_101=choices['visual_101'],conclusion=choices['conclusion'])
(R/'artifacts/blind_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
