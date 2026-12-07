import csv
from datetime import datetime, timedelta, timezone
from html import escape
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "artifacts"
REPORT = ROOT / "reports" / "ЛР13_Отчет_вариант_1.pdf"
ARCHIVE = OUT / "LR13_variant_1.zip"
FONT = Path("C:/Windows/Fonts")
BLUE = colors.HexColor("#183951")


def fmt(number, places=2):
    return f"{number:.{places}f}".replace(".", ",")


def footer(canvas, doc):
    canvas.setStrokeColor(colors.HexColor("#ccd8e0"))
    canvas.line(48, 47, A4[0]-48, 47)
    canvas.setFont("Air", 9)
    canvas.setFillColor(BLUE)
    canvas.drawString(48, 33, "ЛР 13   /   Оценка изображений с помощью FID")
    canvas.drawRightString(A4[0]-48, 33, str(doc.page))


def render():
    result = json.loads((OUT / "results.json").read_text(encoding="utf-8"))
    plan = json.loads((ROOT / "preregistration.json").read_text(encoding="utf-8-sig"))
    moment = datetime.fromisoformat(plan["registered_local"].replace("Z", "+00:00"))
    stamp = moment.astimezone(timezone(timedelta(hours=3))).strftime("%d.%m.%Y, %H:%M:%S МСК")
    metrics, curve, stages, env = (result[k] for k in ("metrics", "curve", "stages", "passport"))
    f, k, fi = (metrics[name] for name in ("fid", "kid", "fid_inf"))
    percent = -100 * f["delta"] / f["A"]["mean"]
    h1 = f["above_2s"] and percent >= 20
    h2 = not k["above_2s"]
    h3 = abs(fi["delta"]) < abs(f["delta"])
    verdict = lambda condition: "подтверждена" if condition else "не подтверждена"

    pdfmetrics.registerFont(TTFont("Air", FONT / "arial.ttf"))
    pdfmetrics.registerFont(TTFont("AirBold", FONT / "arialbd.ttf"))
    pdfmetrics.registerFontFamily("Air", normal="Air", bold="AirBold")
    body = ParagraphStyle("body", fontName="Air", fontSize=11, leading=15, spaceAfter=8)
    heading = ParagraphStyle("heading", parent=body, fontName="AirBold", fontSize=20, leading=25,
                             textColor=BLUE, spaceAfter=14)
    sub = ParagraphStyle("sub", parent=body, fontName="AirBold", fontSize=12, leading=16, textColor=BLUE)
    label = ParagraphStyle("label", parent=body, fontSize=9, leading=12,
                           textColor=colors.HexColor("#42586a"))
    flow = []

    def p(value, style=body):
        flow.append(Paragraph(value, style))

    def table(rows, widths):
        t = Table(rows, colWidths=widths, hAlign="LEFT", repeatRows=1)
        t.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, 0), "AirBold"), ("FONTNAME", (0, 1), (-1, -1), "Air"),
            ("FONTSIZE", (0, 0), (-1, -1), 9.5), ("BACKGROUND", (0, 0), (-1, 0), BLUE),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("ALIGN", (1, 0), (-1, -1), "CENTER"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#edf3f7"), colors.white]),
            ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        flow.extend((t, Spacer(1, 12)))

    p("Донской государственный технический университет", sub)
    p("09.04.02 «Информационные системы и технологии»<br/>Дисциплина «Искусственный интеллект в креативных технологиях»")
    flow.append(Spacer(1, 143))
    p("ЛАБОРАТОРНАЯ РАБОТА № 13", label)
    p("Оценка изображений<br/>с помощью FID", heading)
    p("Вариант 1 · набор «диск» · число изображений 500 → 2000", sub)
    flow.append(Spacer(1, 76))
    p("Выполнил Скрыпник Михаил Дмитриевич<br/>Группа МИК11")
    flow.append(Spacer(1, 133))
    p("Ростов-на-Дону · 2026", label)

    flow.append(PageBreak())
    p("1. Постановка и протокол", heading)
    p("Цель работы — измерить, как меняется FID одной GAN при увеличении числа изображений, и сопоставить этот эффект с разбросом по случайным подвыборкам.")
    table([["Режим", "Модель", "Реальных", "Сгенерированных", "Предобработка"],
           ["A", "base_3000", "500", "500", "bilinear"], ["B", "base_3000", "2000", "2000", "bilinear"]],
          [65, 92, 82, 122, 128])
    p("Гипотезы и допуск", sub)
    p(f"Запись до запуска · {stamp} · preregistration.json")
    p("<b>H1.</b> В B средний FID снизится минимум на 20% относительно A и больше чем на 2s(A). "
      "<b>H2.</b> Модуль изменения KID останется в пределах 2s(A) для KID. "
      "<b>H3.</b> Модуль изменения fid_inf будет меньше модуля изменения FID. "
      "Порог |Δ| > 2s(A) взят из методички как описательный критерий.")
    p("Данные и этапы расчёта", sub)
    p("Сцены RGB 32×32 генерируются библиотекой ЛР 7. Параметры диска — координаты центра и радиус. "
      "GAN из ЛР 11 обучена на 4096 сценах, seed 101, batch 64, Adam, lrG = lrD = 0,0002, β<sub>1</sub> = 0,5, "
      "z = 32, ненасыщающая потеря. Снимки сделаны на шагах 300, 700, 1500 и 3000, seed генерации 500 + шаг. "
      "Для FID взяты первые 2048 обучающих сцен и пул соответствующей стадии. Пулы GAN сохранены в uint8.")
    p("Команда <b>python train.py</b> обучает GAN, <b>python extract.py</b> сохраняет признаки, "
      "<b>python calculate.py</b> строит таблицы и рисунки. В reports/ сохранены журналы выполнения.")
    p("Метрики", sub)
    p("FID = ||μ<sub>r</sub> − μ<sub>g</sub>||² + tr(C<sub>r</sub> + C<sub>g</sub> − 2√M), где M = √C<sub>r</sub> C<sub>g</sub> √C<sub>r</sub>. Для KID используется несмещённая "
      "оценка MMD²: средние ядер внутри каждого пула исключают диагональ, между пулами включают все пары. "
      "Ядро k(x, y) = (x·y / 2048 + 1)³. У несмещённой оценки KID возможны отрицательные значения.")
    p("Контроль формулы", sub)
    p(f"Для независимых выборок из N(0, I<sub>2048</sub>), seed 2026, FID равен "
      f"{fmt(result['gaussian']['500'])} при N = 500 и {fmt(result['gaussian']['2000'])} при N = 2000. "
      "Совпадение генеральных распределений даёт ноль в пределе. Оценки средних и ковариаций по конечным выборкам различаются.")

    flow.append(PageBreak())
    p("2. Результаты", heading)
    data = [["Метрика", "A", "s(A)", "B", "s(B)", "Δ = B − A", "|Δ|/s(A)", "> 2s(A)"]]
    for name, row in metrics.items():
        digits = 3 if name in ("kid", "seconds") else 2
        data.append([name, fmt(row["A"]["mean"], digits), fmt(row["A"]["sd"], digits),
                     fmt(row["B"]["mean"], digits), fmt(row["B"]["sd"], digits),
                     fmt(row["delta"], digits), fmt(row["ratio"], 2), "да" if row["above_2s"] else "нет"])
    table(data, [68, 61, 52, 61, 52, 70, 65, 60])
    p("s — выборочное стандартное отклонение. KID дан в масштабе ×1000, с отсечкой по 1000 изображений. "
      "Время включает один FID по готовым признакам и зависит от реализации и нагрузки CPU.", label)
    with (OUT / "metrics_by_seed.csv").open(encoding="utf-8") as file:
        raw = list(csv.DictReader(file))
    table([["Seed"] + [str(row["seed"]) for row in raw[:5]]] +
          [[f"FID, N={n}"] + [fmt(float(row["fid"])) for row in raw if int(row["n"]) == n] for n in (500, 2000)],
          [104, 77, 77, 77, 77, 77])
    flow.append(Image(OUT / "fid_vs_n.png", width=489, height=237))
    p("Рис. 1. Зависимость FID от N. Отрезки показывают ±1 выборочное SD.", label)
    d = curve["125"]["mean"] - curve["2000"]["mean"]
    p(f"При N = 125 средний FID составил {fmt(curve['125']['mean'])}, при N = 2000 — "
      f"{fmt(curve['2000']['mean'])}, разница крайних точек {fmt(d)}. "
      f"На интервале 500 → 2000 изменение FID равно {fmt(f['delta'])}, "
      f"а разброс меняется с {fmt(f['A']['sd'])} до {fmt(f['B']['sd'])}.")

    flow.append(PageBreak())
    p("3. Стадии обучения и образцы", heading)
    table([["Шаг", "N с каждой стороны", "FID", "Выборочное SD"]] +
          [[step, "1000", fmt(s["mean"]), fmt(s["sd"])] for step, s in stages.items()],
          [90, 165, 112, 122])
    flow.append(Image(OUT / "samples.png", width=489, height=362))
    p("Рис. 2. Снимки базовой GAN по стадиям, подвыборки A и B и реальные тестовые сцены. "
      "На стадиях показано по 16 изображений, для A и B — по 32.", label)
    best = min(stages, key=lambda step: stages[step]["mean"])
    p("На шаге 300 заметен сетчатый шум, на шаге 700 появляются размытые полосатые пятна. "
      "К шагу 1500 пятна собираются в отдельные диски. На шаге 3000 у части дисков яркая кайма и неровная форма, "
      "а фон зернистее реального. "
      f"При одинаковом N = 1000 минимум среднего FID достигнут на шаге {best}.")
    p("Подвыборки A и B взяты из одного пула и показывают похожие дефекты. Сравнение A и B измеряет эффект "
      "объёма выборки. Ранг стадий следует оценивать при одинаковом N с учётом видимых особенностей.")

    flow.append(PageBreak())
    p("4. Анализ и паспорт расчёта", heading)
    p(f"<b>H1 {verdict(h1)}.</b> Снижение FID относительно A составило {fmt(percent)}%; "
      f"|Δ|/s(A) = {fmt(f['ratio'], 2)}. Порог практической пользы — 20%.")
    p(f"<b>H2 {verdict(h2)}.</b> Для KID Δ = {fmt(k['delta'], 3)}; "
      f"|Δ|/s(A) = {fmt(k['ratio'], 2)}. A и B используют соответственно 500 и 1000 признаков на сторону.")
    p(f"<b>H3 {verdict(h3)}.</b> |Δ fid_inf| = {fmt(abs(fi['delta']))}, |Δ FID| = {fmt(abs(f['delta']))}. "
      "fid_inf — свободный член прямой по 1/N для размеров N/4, N/2, N (с округлением вниз). Три точки делают оценку чувствительной к подвыборке.")
    t = metrics["seconds"]
    p(f"Время одного FID изменилось на {fmt(t['delta'], 3)} с, "
      f"|Δ|/s(A) = {fmt(t['ratio'], 2)}. Оно характеризует вычислительные затраты. Допуск в секундах до запуска не задавался.")
    p("Вывод", sub)
    p("При фиксированной GAN размер подвыборки влияет на FID. Для сравнения генераторов нужно фиксировать N, "
      "реальный пул и предобработку. Разброс пяти seed относится к выбору изображений из фиксированных пулов. "
      "Inception обучена на естественных изображениях, поэтому её признаки ограниченно отражают свойства простых сцен 32×32 "
      "и требуют сопоставления с образцами и предметными метриками.")
    p("Паспорт", sub)
    p(f"Дата {stamp.split(',')[0]}. {env['platform']}; CPU, {env['threads']} потока PyTorch. "
      f"Python {env['python']}, torch {env['torch']}, torchvision {env['torchvision']}, "
      f"pytorch-fid {env['pytorch_fid']}, NumPy {env['numpy']}.")
    p("InceptionV3 с оригинальными весами FID, pool3 (2048 признаков). Resize bilinear 32×32 → 299×299, "
      "align_corners=False, antialias=False, нормализация [0,1] → [−1,1] внутри сети. Реальные изображения — первые 2048 "
      "обучающих сцен (seed данных 7). Размеры N = 125, 250, 500, 1000, 2000; случайный отбор без возвращения, seed 101–105.")
    p("Ковариации с делителем N − 1. След корня вычислен как сумма сингулярных чисел произведения центрированных "
      "матриц признаков, нормированных на √(N − 1). SHA-256 весов и параметры GAN записаны в artifacts/results.json.")
    p('Архив материалов · <link href="../artifacts/LR13_variant_1.zip" color="#125b79">LR13_variant_1.zip</link>', label)
    p("Источник методики · ЛР 13 «Оценка изображений с помощью FID», разделы 2, 5, 6, 8–9 и приложение А.", label)

    flow.append(PageBreak())
    p("5. Ответы для защиты", heading)
    answers = (
        "В паспорт входят версии и веса Inception, слой признаков, режим нормализации, resize, источник реальных сцен, размеры обеих выборок, состав пулов, seed и алгоритм отбора, реализация FID и среда.",
        "Конечные выборки имеют разные выборочные средние и ковариации. Величина сдвига зависит от N, размерности, распределения и состава выборок.",
        "Размер выборки смешивается с эффектом модели. Следует пересчитать обе модели при одинаковом N и прочих условиях.",
        "FID использует оценки средних и ковариаций при данном N. fid_inf экстраполирует FID к 1/N = 0. KID — несмещённая оценка MMD² на признаках Inception с кубическим полиномиальным ядром.",
        "Bilinear смешивает соседние пиксели, nearest копирует ближайший. Границы и текстуры после растяжения отличаются, поэтому меняются признаки. Метод resize фиксируют для обеих сторон.",
        "Стадии сравнивают при одинаковом числе сцен, эталонной выборке и resize. Снижение должно превышать разброс, а интерпретацию улучшения подтверждают образцами или предметной метрикой.",
        "Синтетические диски сильно отличаются от фотографий, на которых обучена сеть. Шумы и дрожание границ могут менять FID сильнее интересующих нас свойств формы и положения.",
        "Следует сообщить устойчивое направление на пяти подвыборках, средние и разброс и указать, что величина разности осталась ниже порога 2s(A).",
        "При повторениях фиксированы обученные веса. Seed меняет набор отобранных элементов, поэтому вариативность повторного обучения здесь не измерялась.",
        "Нужны общий реальный пул, одинаковые размеры, один экстрактор с фиксированной предобработкой, результаты по подвыборкам и независимым seed обучения. Образцы и предметные метрики помогают интерпретировать разность.",
    )
    for index, answer in enumerate(answers, 1):
        p(f"<b>{index}.</b> {escape(answer)}")
    SimpleDocTemplate(str(REPORT), pagesize=A4, leftMargin=48, rightMargin=48, topMargin=46,
                      bottomMargin=60, title="ЛР 13. Оценка изображений с помощью FID",
                      author="Скрыпник Михаил Дмитриевич").build(flow, onFirstPage=footer, onLaterPages=footer)


def package():
    files = [*ROOT.glob("*.py"), ROOT / "README.md", ROOT / "requirements.txt",
             ROOT / "preregistration.json", *ROOT.glob("reports/*"), *OUT.glob("*")]
    with ZipFile(ARCHIVE, "w", ZIP_DEFLATED) as bundle:
        for path in sorted(files):
            if path.is_file() and path != ARCHIVE and not path.name.startswith("part13_"):
                bundle.write(path, "LR13/" + path.relative_to(ROOT).as_posix())
    with ZipFile(ARCHIVE) as bundle:
        assert bundle.testzip() is None


if __name__ == "__main__":
    render()
    package()
