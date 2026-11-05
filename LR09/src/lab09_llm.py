from pathlib import Path
import json,itertools,statistics,sys,re
ROOT=Path(__file__).resolve().parents[1]
STYLES=['flat vector illustration','industrial illustration','3D render','watercolor','photography','minimalism','isometric illustration','digital illustration']
COMPOSITIONS=['centered','negative space','close-up','isometric','symmetrical','wide shot']
COLORS='black white gray red orange yellow green blue cyan purple pink amber'.split()
BRIEFS=[
'Нужен плакат для фестиваля робототехники: светящаяся механическая рука в синих и янтарных тонах, без людей и текста.',
'Афиша соревнований роботов-манипуляторов: строгий индустриальный стиль, холодный свет, но только не синий; много пустого места для заголовка.',
'Обложка буклета школьного кружка робототехники: дружелюбный маленький робот на столе, тёплый свет лампы.',
'Баннер для сайта фестиваля: рука-манипулятор берёт светящийся шар, вид крупным планом; палитра - ровно два цвета: чёрный и электрический синий.',
'Иллюстрация к статье об автоматизации склада: ряды стеллажей и робот-погрузчик, изометрия, серо-оранжевая гамма.']
GROUPS=[['arm/hand','glow/lumin/light','blue','amber/orange'],['manipulator/robot/arm','industrial/technical','cold/cool/white/gray','negative space/empty','!blue'],['robot','friendly/cute/small','desk/table','warm/lamp'],['arm/manipulator/robot','sphere/ball/orb','glow/lumin','close-up/close up','black','blue','=2'],['warehouse/shelv/rack','robot/forklift/loader','isometric','gray/grey','orange']]
KEYS={'subject','setting','style','lighting','palette','composition','avoid'}
def prompt(method):
 base='Не используй поиск. Верни только JSON-массив из пяти объектов в исходном порядке. Все значения на английском. Ровно семь полей: subject (3-12 слов), setting (2-12 слов), style (одно из '+str(STYLES)+'), lighting (1-6 слов), palette (массив 1-3 цветов из '+str(COLORS)+'), composition (одно из '+str(COMPOSITIONS)+'), avoid (массив из people, text, logo, watermark, blur; ровно явно запрещённое заказчиком, иначе []). Не добавляй поля.\n'
 if method=='few':base+='Пример вне набора: «Симметричная акварельная открытка: красный дом у реки, мягкий свет, без логотипа». Ответ: [{"subject":"small red riverside house","setting":"beside a river","style":"watercolor","lighting":"soft light","palette":["red"],"composition":"symmetrical","avoid":["logo"]}].\n'
 if method=='few':base+='Ещё пример вне набора: «Минималистичная обложка: белая керамическая ваза на полке, холодный свет, без людей». Ответ: [{"subject":"small white ceramic vase","setting":"on a shelf","style":"minimalism","lighting":"cool light","palette":["white"],"composition":"centered","avoid":["people"]}].\n'
 if method=='step':base+='Последовательно выдели объект и окружение, выбери стиль и композицию, извлеки свет и цвета, проверь запреты и ограничения количества цветов, проверь схему. Выведи только итоговый JSON, без объяснения шагов.\n'
 return base+'\n'.join(f'{i+1}. {x}' for i,x in enumerate(BRIEFS))
def parse(path):
 t=path.read_text(encoding='utf-8').strip()
 if t.startswith('```'):t=re.sub(r'^```(?:json)?\s*|\s*```$','',t)
 return json.loads(t)
def score(data):
 if not isinstance(data,list) or len(data)!=5:return dict(K1=0,K2=0,K3=0)
 valid=[];coverage=[];avoids=[]
 for i,o in enumerate(data):
  if not isinstance(o,dict):valid.append(False);coverage.append(0);avoids.append(False);continue
  ok=set(o)==KEYS
  for k,lo,hi in [('subject',3,12),('setting',2,12),('lighting',1,6)]:ok &= isinstance(o.get(k),str) and lo<=len(o[k].split())<=hi
  ok &= o.get('style') in STYLES and o.get('composition') in COMPOSITIONS
  for k,allowed,lo,hi in [('palette',COLORS,1,3),('avoid',['people','text','logo','watermark','blur'],0,5)]:
   v=o.get(k);ok &= isinstance(v,list) and lo<=len(v)<=hi and all(isinstance(x,str) and x in allowed for x in v) and len(set(map(str,v)))==len(v)
  valid.append(ok);pal=o.get('palette',[]);text=json.dumps(o).lower();hits=[]
  for g in GROUPS[i]:
   hits.append(len(pal)==int(g[1:]) if g.startswith('=') else (g[1:] not in pal if g.startswith('!') else any(x in text for x in g.split('/'))))
  coverage.append(sum(hits)/len(hits));avoids.append(sorted(o.get('avoid',[]))==(['people','text'] if i==0 else []))
 return dict(K1=statistics.mean(valid),K2=statistics.mean(coverage),K3=statistics.mean(avoids))
def summary():
 rows=[]
 for method in ['zero','few','step']:
  paths=[ROOT/f'answers/ctx1_{method}_r{i}.txt' for i in [1,2,3]]
  if not all(p.exists() for p in paths):rows.append(dict(method=method,status='not run',K1=None,K2=None,K3=None,K4=None));continue
  data=[parse(p) for p in paths];s=[score(d) for d in data]
  matches=[a[i].get(k)==b[i].get(k) for a,b in itertools.combinations(data,2) for i in range(5) for k in ['style','composition']]
  rows.append(dict(method=method,status='measured',**{k:statistics.mean(x[k] for x in s) for k in ['K1','K2','K3']},K4=statistics.mean(matches)))
 (ROOT/'artifacts/llm_summary.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
 return rows
if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='score':print(score(parse(Path(sys.argv[2]))))
 else:
  for m in ['zero','few','step']:(ROOT/f'prompts/{m}.txt').write_text(prompt(m),encoding='utf-8')
  print(summary())
