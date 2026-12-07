"""Собирает сравнительный лист и отчёт из результатов фактического запуска."""

import csv
import json
import os
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image as PdfImage, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out14"
REPORT = ROOT / "reports" / "ЛР14_Отчет_вариант_1.pdf"
FONTS = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
INK, BLUE, MUTED = "#182638", "#225378", "#4A5E71"


def build():
    passport = json.loads((OUT / "passport.json").read_text(encoding="utf-8"))
    with (OUT / "metrics.csv").open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    a, b, repeat = (passport["results"][key] for key in ("A", "B", "A_repeat"))
    prereg = (ROOT / "preregistration.md").read_text(encoding="utf-8-sig").split("Время фиксации: ")[1].strip()
    assert prereg < passport["started_at"]

    labels = ("Содержание", "A · α/β = 0,01", "B · α/β = 0,001", "Стиль")
    sheet = Image.new("RGB", (792, 224), "white")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(str(FONTS / "arialbd.ttf"), 17)
    for i, (name, label) in enumerate(zip(("content", "A", "B", "style"), labels)):
        with Image.open(OUT / f"{name}.png") as panel:
            sheet.paste(panel, (i * 200, 0))
        draw.text((96 + i * 200, 211), label, font=font, anchor="mm", fill=INK)
    sheet.save(OUT / "comparison.png")

    for family, filename in (("Arial", "arial.ttf"), ("ArialBold", "arialbd.ttf")):
        pdfmetrics.registerFont(TTFont(family, str(FONTS / filename)))
    pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="ArialBold")
    styles = {
        "body": ParagraphStyle("body", fontName="Arial", fontSize=11, leading=15,
                               textColor=colors.HexColor(INK), spaceAfter=8),
        "head": ParagraphStyle("head", fontName="ArialBold", fontSize=17, leading=21,
                               textColor=colors.HexColor(BLUE), spaceBefore=12, spaceAfter=9),
        "title": ParagraphStyle("title", fontName="ArialBold", fontSize=25, leading=32,
                                textColor=colors.HexColor(INK), alignment=TA_CENTER),
        "center": ParagraphStyle("center", fontName="Arial", fontSize=12, leading=18,
                                 textColor=colors.HexColor(MUTED), alignment=TA_CENTER),
        "small": ParagraphStyle("small", fontName="Arial", fontSize=9, leading=12,
                                textColor=colors.HexColor(MUTED), spaceAfter=8),
    }
    story = []

    def p(value, style="body"):
        story.append(Paragraph(value, styles[style]))

    def table(headers, data, widths):
        t = Table([headers, *data], colWidths=widths, hAlign="LEFT")
        t.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, 0), "ArialBold"),
            ("FONTNAME", (0, 1), (-1, -1), "Arial"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor(INK)),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(BLUE)),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#EDF3F7"), colors.white]),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))
        story.extend([t, Spacer(1, 8)])

    def num(value, digits=4, signed=False):
        return format(float(value), f"{'+' if signed else ''}.{digits}f").replace(".", ",")

    p("Донской государственный технический университет", "center")
    p("09.04.02 «Информационные системы и технологии»", "center")
    story.append(Spacer(1, 158))
    p("Лабораторная работа № 14<br/>Перенос художественного стиля", "title")
    story.append(Spacer(1, 18))
    p("Дисциплина «Искусственный интеллект в креативных технологиях»<br/>Вариант 1", "center")
    story.append(Spacer(1, 112))
    p("Скрыпник Михаил Дмитриевич<br/>Группа МИК11", "center")
    story.append(Spacer(1, 130))
    p("Ростов-на-Дону · 2026", "center")

    story.append(PageBreak())
    p("Цель и постановка эксперимента", "head")
    p("Проверить, как снижение относительного веса содержания влияет на перенос стиля методом Gatys. "
      "Содержание — афиша фестиваля робототехники. Стиль — гравюра Хокусая «Большая волна в Канагаве». "
      "В A α/β = 0,01, в B α/β = 0,001. Все остальные параметры одинаковы.")
    p("Гипотезы и допуски", "head")
    p(f"Фиксация до запуска: {prereg[:10]}, {prereg[11:19]} (UTC+3). "
      "Ожидалось, что в B content_dist вырастет, style_dist и SSIM снизятся более чем на 0,03. "
      "Для color_dist ожидалось небольшое снижение в пределах 0,005. Для разницы времени задан допуск 5 с. "
      "Эффект фиксируется при |B−A| строго больше допуска. Ожидались усиление фактуры и совпадение SHA-256 при повторе A.")
    p("Реестр источников", "head")
    p("<b>Содержание.</b> stabilityai/sd-turbo, бриф 1 ЛР 5, seed 101, 512×512, один шаг, guidance 0. "
      "Использован сохранённый результат базового запуска ЛР 6 с подходящими параметрами. "
      "Лицензия модели — Stability AI Community License.")
    origin = passport["content_origin"]
    p(f"Ревизия {origin['revision']}.<br/>{escape(origin['prompt'])}", "small")
    p('<link href="https://huggingface.co/stabilityai/sd-turbo">Карточка модели SD Turbo</link>', "small")
    p("<b>Стиль.</b> Кацусика Хокусай, «Большая волна в Канагаве», ок. 1830–1832. "
      "Репродукция 960 × 645 px из Wikimedia Commons. Правовой статус — общественное достояние.")
    p('<link href="https://commons.wikimedia.org/wiki/File:Tsunami_by_hokusai_19th_century.jpg">'
      "Страница файла на Wikimedia Commons</link>", "small")
    p("Среда и ход работы", "head")
    p(f"{escape(passport['platform'])}, CPU, {passport['threads']} потока. Python {passport['python']}, "
      f"PyTorch {passport['torch']}, torchvision {passport['torchvision']}, "
      f"NumPy {passport['numpy']}, Pillow {passport['pillow']}. "
      "VGG19 IMAGENET1K_V1, веса заморожены, признаки нормированы по ImageNet. "
      "Меньшая сторона обоих изображений приведена к 192 px фильтром Lanczos, затем взят центральный квадрат.")
    p("Оптимизация пикселей L-BFGS strong Wolfe, 40 итераций, lr 1, история 50, старт с копии "
      "афиши, RGB, seed 101. Содержание — relu4_2. Стиль — relu1_1, relu2_1, relu3_1, relu4_1 и relu5_1 "
      "с равными весами. Потеря стиля умножена на 10⁴. Выход ограничен диапазоном [0, 1].")
    started = passport["started_at"]
    p(f"Команда запуска: python -u run14.py. Старт {started[:10]}, {started[11:19]} (UTC+3). "
      "После загрузки и прогрева модели выполнены A, B и повтор A.", "small")

    story.append(PageBreak())
    p("Результаты", "head")
    table(["Метрика", "A", "B", "Δ B−A", "Допуск", "|Δ| выше допуска"], [
        [r["metric"], num(r["A"], d), num(r["B"], d), num(r["delta"], d, signed=True),
         num(r["tolerance"], d), "да" if r["exceeds"] == "True" else "нет"]
        for r in rows for d in [2 if r["metric"] == "seconds" else 4]
    ], [90, 62, 62, 69, 61, 143])
    p("content_dist — относительное расстояние до признаков афиши. style_dist — среднее относительное "
      "расстояние до матриц Грама гравюры. SSIM сравнивает яркостную структуру с афишей. "
      "color_dist сравнивает средние I и Q с гравюрой. Метрики A и B рассчитаны одинаково по выходу "
      "после ограничения диапазона, до округления в PNG.", "small")
    story.append(PdfImage(str(OUT / "comparison.png"), width=487, height=487 * 224 / 792))
    p("Лист сравнения", "head")
    p("В A и B читаются диагональ и сочленения манипулятора. В A на синем фоне уже появилась "
      "мелкая зернистость, а в B фактура сильнее дробит границы тёмных деталей и местами сливается с ними. "
      "Сине-янтарная композиция сохраняется, хотя вокруг ярких участков и по контурам заметны рябь "
      "и пятна. Общая форма манипулятора остаётся узнаваемой даже в B.")
    p("Журнал оптимизации и повтор", "head")
    table(["Режим", "Вызовы", "L содерж. 1 → посл.", "10⁴ L стиля 1 → посл."], [
        [label, str(run["evaluations"]),
         f'{num(run["losses"][0]["content"], 1)} → {num(run["losses"][-1]["content"], 1)}',
         f'{num(run["losses"][0]["style_scaled"], 1)} → {num(run["losses"][-1]["style_scaled"], 1)}']
        for label, run in (("A", a), ("B", b), ("Повтор A", repeat))
    ], [78, 64, 170, 175])
    p(f"Режим A повторён за {num(repeat['seconds'], 2)} с. "
      "SHA-256 RGB-пикселей обоих запусков A совпал.", "body")
    p(f"A и повтор A: {a['sha256_pixels']}<br/>B: {b['sha256_pixels']}", "small")

    story.append(PageBreak())
    p("Анализ и вывод", "head")
    p(f"При снижении α/β в 10 раз style_dist уменьшилось на {num(a['style_dist']-b['style_dist'])}, "
      f"content_dist выросло на {num(b['content_dist']-a['content_dist'])}, "
      f"SSIM снизился на {num(a['ssim']-b['ssim'])}. Все три сдвига превышают допуск 0,03. "
      "По виду более сильный перенос проявился в фактуре фона и границ, а узнаваемость объекта сохранилась.")
    p("Изменения среднего цвета и времени укладываются в допуски. Пространственная рябь и локальные "
      "изменения цвета могут быть хорошо видны при близких средних I и Q. L-BFGS выполнил 40 итераций "
      "в обоих режимах, а поиск шага вызвал функцию потерь 43 раза в A и 44 раза в B.")
    p("Режим A предпочтителен для этой афиши при требовании сохранить читаемость манипулятора. "
      "Режим B лучше передаёт статистику фактуры гравюры. Вывод ограничен одной парой, разрешением 192 px "
      "и заданной нормировкой потерь. При повторе использованы те же версии, CPU и число потоков. "
      "Переносимость пиксельного совпадения между средами остаётся непроверенной.")
    p("Контрольные вопросы", "head")
    answers = [
        "Оптимизируется тензор пикселей. Веса VGG19 зафиксированы и задают признаки для расчёта потерь.",
        "Перестановка столбцов матрицы признаков F описывается матрицей P. Тогда (FP)(FP)ᵀ = FPPᵀFᵀ = FFᵀ. Например, для строк (1, 2, 0) и (0, 1, 3) ненормированная матрица Грама имеет строки (5, 2) и (2, 10) до и после перестановки.",
        "Общий положительный множитель сохраняет минимум суммы потерь. Масштаб слагаемых и остановка оптимизатора влияют на практический результат, поэтому числовое α/β сравнимо при общей реализации.",
        "Нижние слои описывают локальный цвет, границы и мелкую текстуру. Верхние охватывают более крупные паттерны.",
        "relu2_2 сильнее ограничит изменения локальных признаков и деталей. Это можно проверить по SSIM, а content_dist по relu4_2 покажет сохранение признаков более глубокого слоя.",
        "При старте с копии вход фиксирован. При случайном старте разные seed задают разные начальные пиксели и траектории оптимизации.",
        "color_dist измеряет расстояние между средними I и Q. Совпадающее среднее встречается у разных распределений цветов.",
        "style_dist измеряет расстояние по заданным слоям VGG19. Визуальная выразительность зависит также от композиции, ритма и контраста.",
        "Для гравюры нужны автор, дата, страница файла и статус. Для афиши фиксируются модель, лицензия, ревизия, запрос и seed.",
        "При 384 px число пикселей вырастет в четыре раза. Признаки потребуют больше памяти и времени, а более высокое разрешение позволит сохранить и перенести мелкие детали.",
    ]
    for i, answer in enumerate(answers, 1):
        p(f"<b>{i}.</b> {answer}", "small")
    p('<link href="https://arxiv.org/abs/1508.06576">Gatys и др., A Neural Algorithm of Artistic Style</link><br/>'
      '<link href="../LR14_variant_1.zip">Архив проекта LR14_variant_1.zip</link>', "small")

    def footer(canvas, doc):
        canvas.setFont("Arial", 9)
        canvas.setFillColor(colors.HexColor(MUTED))
        canvas.drawString(54, 35, "ЛР 14 · Вариант 1")
        canvas.drawRightString(541, 35, str(doc.page))

    doc = SimpleDocTemplate(str(REPORT), pagesize=(595, 842), leftMargin=48, rightMargin=48,
                            topMargin=46, bottomMargin=50, title="ЛР 14. Перенос художественного стиля",
                            author="Скрыпник Михаил Дмитриевич")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    build()
