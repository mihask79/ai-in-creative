import json
from pathlib import Path
from datetime import datetime
r=Path('LR11')
review=dict(reviewed_at=datetime.now().astimezone().isoformat(),files=['samples_A.png','samples_B.png','progress_comparison.png','real.png'],description='В обоих режимах появляются желтые объекты с разными положениями и размерами на темном фоне; одинаковый единственный образец не повторяется во всем листе. Контуры мягкие, встречаются вытянутые и деформированные диски, а часть объектов бледная; заметна периодическая клетчатая текстура фона. У B на seed 101 чаще видны компактные яркие диски, но встречаются и вытянутые формы: по одному листу нельзя заключить о преимуществе на пяти seed. На шаге 100 преобладает клетчатый шум, на 300 видны слабые пятна, на 700 возникают различимые желтые объекты; к 1500 они контрастнее, однако артефакты сохраняются.')
(r/'artifacts/visual_review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2),encoding='utf-8')
p=r/'src/extract_library.py';s=p.read_text(encoding='utf-8');s=s.replace("Path('LR11/lab11_lib.py').write_text", "s=s.replace('\\nhist[\"d_fake\"]', '\\n            hist[\"d_fake\"]')\nPath('LR11/lab11_lib.py').write_text");p.write_text(s,encoding='utf-8')
