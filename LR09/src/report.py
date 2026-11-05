from pathlib import Path
import json,csv,hashlib,zipfile,sys
from html import escape
from lab09_llm import BRIEFS
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,PageBreak
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
ROOT=Path(__file__).resolve().parents[1]
def main():
 pre=json.loads((ROOT/'artifacts/preregistration.json').read_text(encoding='utf-8'));env=json.loads((ROOT/'artifacts/environment.json').read_text(encoding='utf-8'));summary=json.loads((ROOT/'artifacts/summary.json').read_text(encoding='utf-8'));llm=json.loads((ROOT/'artifacts/llm_summary.json').read_text(encoding='utf-8')); records=json.loads((ROOT/'artifacts/measurements.json').read_text(encoding='utf-8'))
 pdfmetrics.registerFont(TTFont('Arial','C:/Windows/Fonts/arial.ttf'));pdfmetrics.registerFont(TTFont('ArialBold','C:/Windows/Fonts/arialbd.ttf'))
 st=getSampleStyleSheet()
 for name,size,leading,font in [('BodyRU',10,15,'Arial'),('SmallRU',8,11,'Arial'),('HeadingRU',16,21,'ArialBold'),('TitleRU',24,32,'ArialBold')]:st.add(ParagraphStyle(name,fontName=font,fontSize=size,leading=leading,spaceAfter=10,keepWithNext=name in ['HeadingRU','TitleRU']))
 story=[];md=[]
 def add(t,style='BodyRU'):
  t=t.replace('—','-').replace('–','-');story.append(Paragraph(t,st[style]));md.append(t.replace('<br/>','\n'))
 def head(t):add(t,'HeadingRU')
 def page():story.append(PageBreak())
 def table(headers,rows,widths):
  data=[[Paragraph(escape(str(x)),st['SmallRU']) for x in row] for row in [headers]+rows]
  tb=Table(data,colWidths=widths,repeatRows=1);tb.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dfeaf4')),('GRID',(0,0),(-1,-1),.4,colors.HexColor('#c4ced8')),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]));story.append(tb);story.append(Spacer(1,12));md.extend([' | '.join(map(str,row)) for row in [headers]+rows])
 def f(x):return f'{x:.4f}'
 story.append(Spacer(1,30));add('Донской государственный технический университет');story.append(Spacer(1,50));add('Лабораторная работа № 9','TitleRU');add('Промпт-инжиниринг','TitleRU');add('Вариант 1. Афиша фестиваля робототехники');add('Фактор: стилевая фраза flat vector illustration');story.append(Spacer(1,45));add('Дисциплина: «Искусственный интеллект в креативных технологиях»');add('Выполнил: Скрыпник Михаил Дмитриевич<br/>Группа: МИК11');story.append(Spacer(1,45));add('Ростов-на-Дону, 2026<br/>Эксперимент: 2 ноября 2026 года<br/>Отчёт оформлен: 5 ноября 2026 года');add('Часть 1: контролируемый эксперимент SD Turbo. Часть 2: демонстрация структурированных ответов и расчёта K1-K4 в общем контексте; независимые новые чаты не использовались.','SmallRU')
 page();head('1. Цель и план эксперимента')
 add('Проверить, повышает ли одна стилевая фраза соответствие изображения заданному стилю сильнее разброса между seed, и сохранить узнаваемость механической руки. Во второй части сравнить zero-shot, few-shot и пошаговые инструкции по K1-K4.')
 add('Вариант 1 принят по последовательности предыдущих работ репозитория; номер в журнале отдельно не предоставлен. Контекст c = 1, фактор k = 1.')
 add('Запрос A: '+pre['A']+'<br/>Запрос B: '+pre['B']+'<br/>Текст-цель CLIP: '+pre['target'])
 add('Предрегистрация: '+pre['date']+' (UTC), то есть 10:46:09 по Москве. Запись создана до загрузки модели и генерации изображений; исходный файл artifacts/preregistration.json сохранён.')
 table(['Метрика','Ожидание','Практический допуск'],[['clip_target','Рост, превышающий 2s','1 пункт'],['clip_subject','Падение не более допуска','1 пункт'],['edge','Рост резкости границ','10% среднего A'],['contrast','Изменение в пределах допуска','10% среднего A']],[95,250,150])
 add('Для каждого режима используются seed 101-105. Размер 512×512, 1 шаг, guidance_scale = 0, CPU float32. Меняется только одна фраза. Вычисляются среднее A, выборочное s(A), среднее B, Δ = B - A, |Δ|/s и признак |Δ| > 2s. Практический эффект проверяется отдельно по допуску.')
 head('2. Данные и происхождение')
 add('Базовый запрос, стилевая фраза и пять синтетических описаний заказчика взяты из методички, вариант 1 и приложение Б. Логотипы и названия производителей в запросы не включены; результат является учебным концептом.')
 add('SD Turbo: условия сохранены из предыдущей работы в assignment/model_LICENSE.md; CLIP: MIT, файл assignment/CLIP_LICENSE.txt. Веса не входят в архив. Фактический запуск выполнен локально в Windows, без Engee и Julia.')
 page();head('3. Среда и паспорт запуска')
 table(['Параметр','Значение'],[[k,str(v)] for k,v in env.items()],[125,370])
 add('SD Turbo использует закреплённую ревизию, но локально доступны веса fp16, приведённые к float32. Это отклонение от загрузки исходных float32-весов методички: численного совпадения с демонстрацией не ожидается. Версии пакетов отличаются от Engee; применена работоспособная локальная среда LR05/.venv.')
 add('CLIP ViT-L/14 загружен в ревизии 32bd64288804d66eefd0ccbe215aa642df71cc41; SHA-256 весов проверена по метаданным репозитория. Сходство - косинус нормированных эмбеддингов × 100; не CLIPScore. Edge - средняя величина градиента Собеля яркости / 8 с отражением границ; contrast - стандартное отклонение яркости.')
 add('Команды из корня репозитория:<br/>python LR09/src/prepare_clip.py<br/>LR05/.venv/Scripts/python.exe LR09/src/experiment.py<br/>python LR09/src/lab09_llm.py<br/>Повторный эксперимент следует запускать в копии каталога: предрегистрация защищена от перезаписи.')
 page();head('4. Результаты части 1')
 table(['Метрика','A','s(A)','B','Δ','|Δ|/s','>2s','Допуск','Вне допуска'],[[r['metric'],f(r['A']),f(r['s']),f(r['B']),f(r['delta']),f(r['ratio']) if r['ratio'] is not None else 'н/д','да' if r['criterion_2s'] else 'нет',f(r['tolerance']),'да' if r['practical'] else 'нет'] for r in summary],[67,49,48,49,49,48,35,48,52])
 add('Все исходные измерения по 10 изображениям: artifacts/measurements.json; полная таблица CSV прилагается. Критерий 2s - учебная эвристика, а не тест с установленным уровнем p-value.')
 story.append(Image(str(ROOT/'artifacts/comparison.png'),width=495,height=495*550/1024));add('Сравнение A и B, seed 101. Слева базовый запрос, справа добавлена стилевая фраза.','SmallRU')
 add((ROOT/'artifacts/visual_analysis.txt').read_text(encoding='utf-8'))
 page();head('5. Анализ и вывод части 1')
 for r in summary:
  add(f"{r['metric']}: Δ = {f(r['delta'])}; |Δ|/s = {f(r['ratio']) if r['ratio'] is not None else 'не определено'}. По критерию 2s эффект {'обнаружен' if r['criterion_2s'] else 'не обнаружен'}; величина изменения {'превышает' if r['practical'] else 'не превышает'} заранее заданный допуск.")
 target=summary[0];subject=summary[1]
 add('Гипотеза о росте clip_target сверх разброса и допуска '+('подтверждена.' if target['delta']>0 and target['criterion_2s'] and target['practical'] else 'не подтверждена в полной формулировке.')+' Контроль предмета: '+('падение clip_subject не превышает 1 пункт.' if subject['delta']>=-1 else 'clip_subject падает более чем на 1 пункт, что указывает на уход от предмета.'))
 add('CLIP измеряет соответствие тексту, а не эстетическое качество. Увеличение edge может отражать чёткие контуры векторной графики, а не улучшение рисунка. Вывод относится к указанным промптам, пяти seed, одной ревизии модели и локальной среде. Для уточнения эффекта нужны дополнительные seed, анализ парных разностей B-A и независимая визуальная оценка.')
 head('6. Часть 2: ответы и оценка')
 add('По пяти описаниям заказчика подготовлены девять JSON-ответов: по три варианта для zero-shot, few-shot и пошаговых инструкций. Всего 45 объектов с семью полями. Исходные ответы сохранены в answers/ctx1_zero_r1.txt ... ctx1_step_r3.txt; тексты запросов - в prompts/.')
 add('Условия: демонстрация от 05.11.2026 в общем контексте; независимые новые чаты и отдельные вызовы модели не выполнялись. В ответах использованы общие шаблоны и различные формулировки subject. Это адаптация задания: она проверяет работу схемы и оценщика, но не позволяет оценить причинное влияние приёма запроса или независимую воспроизводимость.')
 table(['Приём','Ответов','K1','K2','K3','K4'],[[x['method'],'3',f(x['K1']),f(x['K2']),f(x['K3']),f(x['K4'])] for x in llm],[145,90,65,65,65,65])
 add('Метрики рассчитаны программой по файлам ответов. Во всех 45 объектах выполнена схема, сохранены смысловые элементы и точные запреты. Style и composition совпадают во всех 30 попарных сравнениях каждого набора; поэтому K4 = 1. В общем контексте и при общих шаблонах такая согласованность ожидаема и не доказывает стабильность при новых независимых запусках.','SmallRU')
 page();head('7. Методика и ограничения части 2')
 add('В предоставленном PDF приложение В заявлено в оглавлении, но файл заканчивается пустой страницей 48: код lab09_llm.py и точные закрытые списки style/composition/colors отсутствуют. Поэтому создана явно обозначенная локальная схема: 8 стилей, 6 композиций, 12 цветов. Она полностью включена в каждый запрос. Для строгого совпадения с преподавательским оценщиком нужен исходный lab09_llm.py из архива работы.')
 add('K1 - доля объектов, соответствующих семи полям и ограничениям типов, длины и списков. K2 - средняя доля покрытых смысловых групп приложения Б, включая отсутствие blue и точное количество цветов. K3 - точное совпадение avoid с прямыми запретами; для первого описания [people,text], для остальных []. K4 - согласие style и composition: 3 пары повторов × 5 объектов × 2 поля = 30 сравнений на приём.')
 add('Проверка: python LR09/src/lab09_llm.py score путь_к_ответу; сводка: python LR09/src/lab09_llm.py. K1-K3 = 1 отражает потолок на данном наборе. Равенство K4 не выявляет различий между приёмами. Для строгого эксперимента методички нужно повторить три запроса по три раза в новых чатах, фиксируя сервис, модель, режим и дату каждого обращения.')
 head('Описания заказчика, контекст 1')
 for i,brief in enumerate(BRIEFS,1):add(str(i)+'. '+escape(brief),'SmallRU')
 page();head('8. Ответы на контрольные вопросы')
 answers=[
'Пять seed позволяют оценить разброс A. На одном seed различие может быть случайной особенностью шума.',
'|Δ| > 2s сравнивает изменение с разбросом A; практическая польза определяется отдельным допуском. Это не доказательство причинности и не формальный уровень значимости.',
'При guidance_scale = 0 отрицательная ветвь не используется. Слова no people в обычном запросе могут привлечь внимание модели к людям.',
'Рост clip_target без видимой смены изображения означает ограниченность или чувствительность метрики; нужны визуальная проверка и серия seed.',
'clip_subject контролирует уход от базового предмета. Тревожный результат здесь - падение среднего более чем на 1 пункт.',
'Если edge не меняется сверх разброса, доказательств роста детализации в данном режиме нет. Нельзя обобщать это на все модели и запросы.',
'K1 оценивает корректность отдельного ответа, K4 - согласие между повторами. Несколько разных корректных ответов дают высокий K1 и низкий K4.',
'Новый чат исключает влияние предыдущих примеров и ответов на следующий повтор.',
'Правило, отсутствующее в запросе, делает проверку несправедливой: оно должно быть сообщено модели до ответа.',
'30 сравнений K4 не независимы: повторно используются одни и те же ответы и объекты. Три повтора дают широкую неопределённость.',
'При скрытой модели следует указать сервис, дату, видимый режим и «автовыбор; точная модель неизвестна».']
 for i,a in enumerate(answers,1):add(str(i)+'. '+a,'SmallRU')
 page();head('9. Итоговый вывод')
 add('Для варианта 1 выполнено контролируемое сравнение запросов на пяти seed в каждом режиме. Добавление flat vector illustration повысило clip_target с 12,0264 до 16,7452: изменение +4,7188 пункта превышает практический допуск, но не порог 2s (отношение 1,6428). Поэтому гипотеза о росте сверх разброса не подтверждена, хотя визуальное действие стилевой фразы наблюдается.')
 add('Среднее edge увеличилось на 18,29%, что превышает и 2s, и допуск 10%. Contrast уменьшился на 4,05%, оставаясь в пределах допуска; clip_subject вырос на 0,4602 пункта. Следовательно, более выраженные контуры достигнуты без обнаруженного ухода от предмета. Практически фраза полезна для иллюстративной подачи, однако рост общего качества из этих метрик не следует.')
 add('В части 2 сохранены девять демонстрационных ответов и рассчитаны K1-K4: все критерии равны 1,000 для каждого набора. Проверка схемы, полноты и запретов пройдена. Различий между приёмами в этом примере нет. Общий контекст и шаблоны ограничивают вывод: независимый эксперимент по сравнению приёмов методички не проведён.')
 head('10. Состав материалов')
 add('Архив artifacts/LR09_variant_1.zip: исходный код, изображения, таблицы, гипотезы, паспорт, запросы, методичка и отчёт. answers/README.md описывает происхождение демонстрационных ответов. Часть 1 выполнена экспериментально, часть 2 - в адаптированном демонстрационном формате.','SmallRU')
 page();head('Приложение А. Пример сохранённого ответа')
 add('Файл answers/ctx1_zero_r1.txt. Пять объектов в порядке описаний заказчика. Остальные восемь ответов приложены к архиву.','SmallRU')
 example=json.loads((ROOT/'answers/ctx1_zero_r1.txt').read_text(encoding='utf-8'))
 table(['№','Предмет и окружение','Стиль и композиция','Свет, палитра, запреты'],[[str(i),o['subject']+'; '+o['setting'],o['style']+'; '+o['composition'],o['lighting']+'; palette: '+', '.join(o['palette'])+'; avoid: '+str(o['avoid'])] for i,o in enumerate(example,1)],[25,185,130,155])
 add('Представление для чтения: значения полей показаны без изменения содержания. Полный JSON с исходными ключами находится в указанном файле.','SmallRU')
 page();head('Приложение Б. Измерения по seed')
 table(['Режим','Seed','clip_target','clip_subject','edge','contrast','Время, с'],[[r['mode'],r['seed'],f(r['clip_target']),f(r['clip_subject']),f(r['edge']),f(r['contrast']),f(r['seconds'])] for r in records],[45,45,85,85,75,75,85])
 add('Время относится к генерации изображения, оценка CLIP выполнена после всей серии. Прогрев не включён. Строки соответствуют файлам A_101.png ... B_105.png. Полные значения без округления сохранены в measurements.json.','SmallRU')
 head('Источники и материалы')
 add('1. Лабораторная работа № 9. Промпт-инжиниринг. Методические указания, дисциплина «Искусственный интеллект в креативных технологиях». Предоставленный PDF, 48 страниц: разделы 2, 5, 7-9, приложения А и Б.','SmallRU')
 add('2. Локальные материалы эксперимента от 02.11.2026: preregistration.json, environment.json, measurements.json, summary.json, visual_analysis.txt и run.log. Предрегистрация сохранена до генерации.','SmallRU')
 add('3. Метаданные закреплённой ревизии CLIP и SHA-256 весов: configs/clip_repository_metadata.json и configs/clip_weight_verification.json. Лицензии сохранены в assignment/.','SmallRU')
 def footer(c,d):c.setFont('Arial',8);c.drawString(45,25,'ЛР 9 • Вариант 1 • Отчёт от 05.11.2026');c.drawRightString(550,25,str(d.page))
 out=ROOT/'reports/ЛР09_Отчет_вариант_1.pdf';SimpleDocTemplate(str(out),pagesize=A4,rightMargin=45,leftMargin=45,topMargin=40,bottomMargin=45).build(story,onFirstPage=footer,onLaterPages=footer)
 (ROOT/'reports/Отчет.md').write_text('\n\n'.join(md),encoding='utf-8')
 with (ROOT/'artifacts/measurements.csv').open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
 with (ROOT/'artifacts/summary.csv').open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=list(summary[0]));w.writeheader();w.writerows(summary)
 print(out)
if __name__=='__main__':main()
