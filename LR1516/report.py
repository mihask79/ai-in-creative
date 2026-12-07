"""Build the PDF report from the recorded experiment and expert status."""
import json
import os
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

from protocol import ROOT

OUT = ROOT / "results"
REPORT = ROOT / "reports/ЛР15-16_Отчет_вариант_1.pdf"
WIDTH = 487
INK = colors.HexColor("#12233B")
BLUE = colors.HexColor("#174F73")
PAPER = colors.HexColor("#EBF1F6")


def build():
    passport = json.loads((OUT / "passport.json").read_text(encoding="utf-8"))
    rows = passport["entries"]
    a, b = (passport["series_means"][k] for k in "AB")
    dv = passport["series_diversity"]
    repeat = passport["repeat_A1"]
    expert = passport["expert"]
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    pdfmetrics.registerFont(TTFont("Body", str(fonts / "arial.ttf")))
    pdfmetrics.registerFont(TTFont("Bold", str(fonts / "arialbd.ttf")))
    pdfmetrics.registerFontFamily("Body", normal="Body", bold="Bold")
    styles = {
        "p": ParagraphStyle("p", fontName="Body", fontSize=11, leading=15, textColor=INK, spaceAfter=8),
        "small": ParagraphStyle("small", fontName="Body", fontSize=9, leading=12, textColor=INK, spaceAfter=8),
        "title": ParagraphStyle("title", fontName="Bold", fontSize=25, leading=31,
                                textColor=INK, alignment=TA_CENTER),
        "center": ParagraphStyle("center", fontName="Body", fontSize=12, leading=17,
                                 textColor=INK, alignment=TA_CENTER),
        "h": ParagraphStyle("h", fontName="Bold", fontSize=17, leading=22, textColor=BLUE,
                            spaceBefore=9, spaceAfter=9, keepWithNext=True),
    }
    story = []

    def p(value, kind="p"):
        story.append(Paragraph(value, styles[kind]))

    def table(headers, data, widths):
        t = Table([headers, *data], colWidths=widths, hAlign="LEFT", repeatRows=1)
        t.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, 0), "Bold"),
            ("FONTNAME", (0, 1), (-1, -1), "Body"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("TEXTCOLOR", (0, 1), (-1, -1), INK),
            ("BACKGROUND", (0, 0), (-1, 0), BLUE),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [PAPER, colors.white]),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.extend([t, Spacer(1, 8)])

    def picture(name, width=WIDTH):
        im = Image(str(OUT / name))
        im.drawHeight = width * im.imageHeight / im.imageWidth
        im.drawWidth = width
        im.hAlign = "LEFT"
        story.extend([im, Spacer(1, 7)])

    def num(value, digits=2, signed=False):
        return format(value, f"{'+' if signed else ''}.{digits}f").replace(".", ",")

    p("Донской государственный технический университет", "center")
    p("09.04.02 «Информационные системы и технологии»", "center")
    story.append(Spacer(1, 145))
    p("Лабораторная работа № 15–16<br/>Конвейер генерации<br/>и стилизации изображений", "title")
    story.append(Spacer(1, 22))
    p("Искусственный интеллект в креативных технологиях<br/>Вариант 1", "center")
    story.append(Spacer(1, 94))
    p("Скрыпник Михаил Дмитриевич<br/>Группа МИК11", "center")
    story.append(Spacer(1, 115))
    p("Ростов-на-Дону · 2026", "center")
    story.append(PageBreak())

    p("1. Спецификация и протокол", "h")
    p("Фестиваль робототехники заказывает шесть квадратных афиш. Темы по порядку — конвейер, "
      "шагающий робот, подводный дрон, марсоход, сортировка посылок и футбол роботов. На каждой афише "
      "должен читаться светящийся силуэт механической руки. Палитра глубокая синяя и янтарная. "
      "Композиция чистая. Исключены видимый текст, логотипы и люди.")
    p("Протокол записан 07.12.2026 в 16:08 МСК. Эксперимент начат "
      f"{passport['started_at'][11:19]} МСК. SHA-256 исходной спецификации сохранён в паспорте.")
    p("В A запросы преобразованы из JSON-ответа Codex. В B использован шаблон «тема + бриф целиком». "
      "Модель, шесть seed, стиль и нерезкое маскирование одинаковы внутри каждой пары. "
      "Гипотеза H1 предсказывает преимущество A в среднем CLIP с брифом ≥ 2 пункта после обработки. "
      "H2 предсказывает совпадение полного повтора A1 по SHA-256 RGB-пикселей.")
    table(["Критерий слепой оценки", "Вес", "Требование"], [
        ["К1. Соответствие брифу", "0,50", "Тема, рука, палитра и запреты"],
        ["К2. Узнаваемость стиля", "0,20", "Контур, плоскостные пятна, фактура"],
        ["К3. Пригодность афиши", "0,30", "Читаемый предмет и чистый кадр"],
    ], [173, 49, 265])
    p("Два человека независимо ставят 1–5 по трём критериям. Бинарный порог принятия — "
      "взвешенная оценка ≥ 4. Для выпуска серии нужны κ ≥ 0,4, совпадение повтора и ≥ 5 из 6 "
      "афиш, принятых обоими с К1 и К3 ≥ 4 у каждого. Подробные уровни шкалы — в spec.md.")
    p("2. Данные и права", "h")
    p("Источник стиля — «Большая волна в Канагаве» Кацусики Хокусая, репродукция "
      "Wikimedia Commons, общественное достояние. Генератор SD Turbo используется на условиях "
      "Stability AI Community License. CLIP и VGG19 служат для вычисления признаков. Реестр со ссылками "
      "и текст лицензии модели находятся в rights.md и data/model_LICENSE.md. "
      "Входы — бриф, темы и репродукция.")
    p("Паспорт и подпись к серии содержат маркировку «Создано с применением ИИ». "
      "За выпуск отвечает студент после проверки брифа, прав и экспертного допуска.")
    story.append(PageBreak())

    p("3. Конвейер и паспорт", "h")
    table(["Звено", "Настройки эксперимента"], [
        ["Запрос", "6 объектов JSON в A, шаблон «тема + бриф» в B"],
        ["Генерация", "SD Turbo, 512×512, 1 шаг, guidance 0, seed 101–106"],
        ["Стилизация", "VGG19, 192×192, α/β = 0,01, L-BFGS до 40 итераций"],
        ["Постобработка", "Гауссово нерезкое маскирование, сила 1,0, σ = 1,0"],
        ["Оценка", "CLIP ViT-L/14, признаки VGG19, Собель, слепая оценка, SHA-256"],
    ], [112, 375])
    p("Стилизация стартует с уменьшенного оригинала. Содержание измеряется на relu4_2, "
      "стиль — по нормированным матрицам Грама на relu1_1…relu5_1. После стилизации резкость "
      "усиливается на вещественном тензоре, затем результат сохраняется в RGB PNG.")
    env = passport["environment"]
    p(f"Среда — Python {env['python']}, torch {env['packages']['torch']}, "
      f"torchvision {env['packages']['torchvision']}, diffusers {env['packages']['diffusers']}, "
      f"transformers {env['packages']['transformers']}, CPU, {env['threads']} потока. "
      "Использованы локальные вычисления в Windows. Веса генератора взяты из fp16-варианта "
      "и приведены к float32 для вычислений. Паспорт содержит полные ревизии, параметры, тайминги, "
      "запросы, хеши и результаты.")
    p("4. Работа с ассистентом", "h")
    p("Запись № 1. Codex составил шесть объектов с полями subject, setting, style, lighting, "
      "palette, composition, avoid. Все шесть прошли проверку схемы и сохранения палитры, "
      "силуэта руки и запретов. Смысловая сверка показала, что промышленная иллюстрация передаёт "
      "предметную область, а класс editorial poster отсутствует среди значений поля style.")
    p("Запись № 2. Codex собрал код конвейера и связал его с реализацией ЛР 14. При проверке "
      "изменён порядок округления: маскирование применяется до преобразования в 8-битный PNG. "
      "Запуск, метрики, хеши, исходный запрос к ассистенту и его ответ приложены к архиву.")
    p("В ЛР 9 проверка формы JSON и покрытия требований уже выполнялась раздельно. Итоговый "
      "эксперимент добавляет проверку поведения сгенерированного кода на реальном запуске. "
      "Расхождение между общим текстовым брифом и доступными значениями схемы осталось видимым "
      "в журнале, даже когда JSON прошёл формальную проверку.")
    story.append(PageBreak())

    p("5. Листы серий", "h")
    for series, desc in (("A", "структурированные запросы Codex"), ("B", "тема + полный бриф")):
        p(f"<b>Серия {series}.</b> {desc}. Сверху вниз: исходники, стилизация, финал.", "small")
        picture(f"sheet_{series}.png")
    p("Подпись к сериям — «Создано с применением ИИ». Колонки 1–6 соответствуют темам в порядке "
      "спецификации. PNG в исходном размере находятся в results/.", "small")
    story.append(PageBreak())

    p("6. Автоматическая оценка", "h")
    measures = [
        ("CLIP с брифом, исходные", "clip_brief_raw", 2),
        ("CLIP с брифом, стилизованные", "clip_brief_styled", 2),
        ("CLIP с брифом, финальные", "clip_brief_final", 2),
        ("CLIP с темой, финальные", "clip_theme_final", 2),
        ("Content distance", "content_dist", 3),
        ("Style distance", "style_dist", 3),
        ("Резкость (Собель)", "edge_final", 4),
        ("Время генерации, с", "generation_s", 2),
        ("Стилизация и постобработка, с", "style_and_post_s", 2),
    ]
    summary = [[title, num(a[key], digits), num(b[key], digits), num(b[key]-a[key], digits, True)]
               for title, key, digits in measures]
    for stage, name in (("raw", "исходные"), ("final", "финальные")):
        da, db = (dv[s][stage] for s in "AB")
        summary.append([f"Разнообразие, {name}", num(da, 4), num(db, 4), num(db-da, 4, True)])
    table(["Показатель, среднее по серии", "A", "B", "B − A"], summary, [253, 78, 78, 78])
    keys = ("clip_brief_raw", "clip_brief_final", "clip_theme_final", "content_dist", "style_dist", "edge_final")
    table(["Афиша", "Бриф, исх.", "Бриф, фин.", "Тема, фин.", "Content", "Style", "Собель"], [
        [r["image"], *(num(r[key], digits) for key, digits in zip(keys, (2, 2, 2, 3, 3, 4)))]
        for r in rows
    ], [60, 73, 78, 75, 67, 67, 67])
    p("CLIP — косинус × 100. Разнообразие — среднее расстояние 1 − cos по 15 парам. "
      "Покомпонентные значения и времена сохранены с исходной точностью в metrics.csv.", "small")
    story.append(PageBreak())

    p("7. Слепая оценка и воспроизводимость", "h")
    picture("blind_sheet.png", 410)
    if expert["status"] == "waiting_for_two_human_forms":
        p("Лист содержит 12 финальных афиш в случайном порядке. Два независимо заполненных "
          "бланка от людей ещё не получены. Экспертные баллы и κ отсутствуют. "
          "Ключ и CSV-бланк подготовлены для проведения оценки.")
    else:
        kappa = num(expert["kappa"], 4) if expert["kappa"] is not None else "не определён"
        p(f"По двум независимым бланкам κ = {kappa}. Доля согласия "
          f"{num(expert['observed_agreement'], 4)}, ожидаемая доля {num(expert['expected_agreement'], 4)}.")
        if "series" in expert:
            p("Допуск К1, К3 и взвешенного балла у обоих оценщиков прошли "
              f"A — {len(expert['series']['A']['accepted'])}/6, B — {len(expert['series']['B']['accepted'])}/6.")
    table(["Проверка повтора A1", "SHA-256, первые 24 знака", "Результат"], [
        [label, repeat[step]["saved"][:24], "Совпало" if repeat[step]["equal"] else "Различается"]
        for step, label in (("raw", "Генерация"), ("styled", "Стилизация"), ("final", "Финал"))
    ], [144, 217, 126])
    p("Исходные и повторные SHA-256 полностью приведены в passport.json. Проверка относится "
      "к RGB-пикселям, без метаданных контейнера PNG.", "small")
    story.append(PageBreak())

    p("8. Анализ и решение", "h")
    key = "clip_brief_final"
    delta = b[key] - a[key]
    h1 = ("H1 подтверждена по заданному порогу." if delta <= -2 else
          "H1 не подтверждена. По метрике преимущество у B." if delta >= 2 else
          "Разность в пределах допуска 2 пункта. H1 не подтверждена.")
    pairs = sum(y[key] > x[key] for x, y in zip(rows[:6], rows[6:]))
    p(f"<b>Автоматический уровень.</b> CLIP с брифом после обработки: A {num(a[key])}, "
      f"B {num(b[key])}, разность B − A {num(delta, signed=True)}. B выше в {pairs} из 6 тем. {h1}")
    p("Изменение среднего CLIP с брифом после стилизации и нерезкого маскирования: "
      f"A {num(a[key]-a['clip_brief_raw'], signed=True)}, B {num(b[key]-b['clip_brief_raw'], signed=True)}. "
      f"CLIP с темой в финале составляет {num(a['clip_theme_final'])} у A и {num(b['clip_theme_final'])} у B.")
    p(f"Финальная серия A разнообразнее по признакам CLIP ({num(dv['A']['final'], 3)} против "
      f"{num(dv['B']['final'], 3)}) и ближе к референсу по style distance "
      f"({num(a['style_dist'], 3)} против {num(b['style_dist'], 3)}). B лучше сохраняет исходные "
      f"признаки содержания ({num(b['content_dist'], 3)} против {num(a['content_dist'], 3)}).")
    notes_path = ROOT / "reports/visual_notes.txt"
    if notes_path.exists():
        p(notes_path.read_text(encoding="utf-8").strip())
    if expert["status"] == "waiting_for_two_human_forms":
        p("<b>Экспертный уровень.</b> Согласие с автоматическим результатом можно оценить после "
          "двух независимых бланков. CLIP измеряет соответствие текста и изображения и не проверяет "
          "по отдельности силуэт руки, ограничения и пригодность для выпуска.")
    elif "series" in expert:
        p("<b>Экспертный уровень.</b> Средние взвешенные баллы составили "
          f"A {num(expert['series']['A']['mean'])}, B {num(expert['series']['B']['mean'])}. "
          "Экспертные баллы учитывают условия брифа и пригодность афиши, поэтому оценивают иные свойства, чем CLIP.")
    else:
        p("<b>Экспертный уровень.</b> Требуется уточнить критерии и повторить оценку до раскрытия ключа.")
    p("<b>Воспроизводимость.</b> " + ("H2 подтверждена. Полный повтор A1 совпал по SHA-256."
      if repeat["final"]["equal"] else "H2 не подтверждена. SHA-256 финальных пикселей различается."))
    p("<b>Ограничения.</b> Проверены шесть тем с одним seed на пару и один JSON-ответ. "
      "B содержит точный текст, используемый CLIP в качестве эталона. Изменение формулировки "
      "может менять сходство независимо от выполнения отдельных требований. Для следующего "
      "опыта можно сравнить несколько seed на тему и несколько независимых ответов ассистента, "
      "а CLIP сопоставить с отдельным описанием каждого ограничения и человеческими баллами.")
    release = passport["release"]
    if release["status"] == "release":
        decision = "Выпустить: " + ", ".join(release["series"]) + "."
    elif release["status"] == "revise":
        decision = "Доработать по итогам экспертной оценки."
    elif expert["status"] == "waiting_for_two_human_forms":
        decision = "Выпуск отложен до двух независимых оценок и проверки порога κ."
    else:
        decision = "Выпуск отложен до повторной слепой оценки."
    p(f"<b>Решение по протоколу.</b> {decision}")
    p("9. Архив проекта", "h")
    p("Архив содержит спецификацию, исходники, паспорт, три стадии обработки обеих серий, "
      "полный повтор, метрики, слепой комплект, журнал, реестр прав и план защиты.")

    def footer(canvas, doc):
        if doc.page > 1:
            canvas.setFont("Body", 9)
            canvas.setFillColor(BLUE)
            canvas.drawString(54, 31, "ЛР 15–16 · вариант 1")
            canvas.drawRightString(541, 31, str(doc.page))

    SimpleDocTemplate(str(REPORT), pagesize=(595, 842), leftMargin=48, rightMargin=48,
                      topMargin=46, bottomMargin=48, title="ЛР 15–16. Конвейер генерации и стилизации",
                      author="Скрыпник Михаил Дмитриевич").build(story, onLaterPages=footer)


if __name__ == "__main__":
    build()
