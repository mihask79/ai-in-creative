from pathlib import Path
s=Path('LR11/assignment/text.txt').read_text(encoding='utf-8')
s=s[s.index('import os\n',s.index('Приложение А. Библиотека')):s.index('Приложение Б. Наборы сцен',s.index('Приложение А. Библиотека'))]
import re
s=re.sub(r'\\nPAGE \d+\n','',s)
s=s.replace('# в Engee по умолчанию видно 112 потоков при 5 ядрах — это замедляет обучение','')
s=s.replace('            else:\n', '            else:\n')
s=s.replace('fake + \nsigma', 'fake + sigma')
s=s.replace('# \nминимизируем log(1 − D(G(z)))','# минимаксная')
s=s.replace('# \nмаксимизируем log D(G(z))','# ненасыщающая')
s += '    else:\n        raise ValueError(factor)\n    return a, b\n'
s=s.replace('\nhist["d_fake"]', '\n            hist["d_fake"]')
Path('LR11/lab11_lib.py').write_text(s,encoding='utf-8')
compile(s,'lab11_lib.py','exec')
