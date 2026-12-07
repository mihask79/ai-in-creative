"""Сводка, график, отчёт и архив для завершённой серии LR12."""
import csv
import hashlib
import json
import math
import os
import statistics
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "artifacts"
REPORTS = ROOT / "reports"
PDF = REPORTS / "ЛР12_Отчет_вариант_1.pdf"
METRICS = ("nn_psnr", "coverage", "diversity", "seconds")
HISTORY = ("d_real", "d_fake", "lg", "ld")
BLUE = colors.HexColor("#183351")
GRAY = colors.HexColor("#4A5C70")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_csv(name, fields, rows):
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def collect(plan, runs):
    rows = []
    for metric in METRICS:
        a = [run["metrics"][metric] for run in runs if run["mode"] == "A"]
        b = [run["metrics"][metric] for run in runs if run["mode"] == "B"]
        ma, mb, s = statistics.mean(a), statistics.mean(b), statistics.stdev(a)
        delta = mb - ma
        tol = plan["tolerance"].get(metric)
        ratio = abs(delta) / s if s else ("∞" if delta else None)
        over_2s = abs(delta) > 2 * s
        practical = abs(delta) > tol if tol is not None else None
        verdict = "эффект не найден"
        if over_2s and practical:
            verdict = "помог" if delta > 0 else "навредил"
        rows.append(dict(metric=metric, A=ma, s=s, B=mb, delta=delta,
                         ratio=ratio, over_2s=over_2s, tolerance=tol, practical=practical,
                         verdict=verdict if metric in ("coverage", "nn_psnr") else None))
    (OUT / "summary.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
                                      encoding="utf-8")
    write_csv("metrics_by_seed.csv", ["mode", "seed", *METRICS],
              [dict(mode=r["mode"], seed=r["seed"], **r["metrics"]) for r in runs])
    write_csv("discriminator_log.csv", ["mode", "seed", "step", *HISTORY], [
        dict(mode=r["mode"], seed=r["seed"], step=1 + i * 10, **dict(zip(HISTORY, values)))
        for r in runs for i, values in enumerate(zip(*(r["history"][k] for k in HISTORY)))
    ])
    diagnostic = []
    fig, axes = plt.subplots(1, 2, figsize=(7.8, 2.9), sharey=True, layout="constrained")
    for ax, r in zip(axes, (r for r in runs if r["seed"] == 101)):
        for key, label in [("d_real", "Реальные"), ("d_fake", "Поддельные")]:
            ax.plot(range(1, 1000, 10), r["history"][key], label=label, linewidth=1.2)
        ax.axhline(0.5, color="gray", linestyle=":", linewidth=0.8)
        ax.set(title=f"Режим {r['mode']}", xlabel="Шаг", ylim=(0, 1))
        ax.grid(alpha=0.2)
        ax.legend(loc="center right", fontsize=8)
        for step in plan["snapshots"]:
            end = step // 10
            diagnostic.append(dict(mode=r["mode"], step=step, **r["snapshots"][str(step)],
                                   **{k: statistics.mean(r["history"][k][end - 10:end])
                                      for k in HISTORY}))
    axes[0].set_ylabel("Среднее sigmoid(D(x))")
    fig.savefig(OUT / "discriminator.png", dpi=180)
    plt.close(fig)
    write_csv("snapshots.csv", ["mode", "step", *METRICS[:-1], *HISTORY], diagnostic)
    return rows, diagnostic


def fmt(value, digits=3):
    if value is None:
        return "—"
    if isinstance(value, str):
        return value
    return f"{value:.{digits}f}".replace(".", ",")


def render(plan, env, runs, rows, diagnostic):
    font_dir = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    pdfmetrics.registerFont(TTFont("Body", font_dir / "arial.ttf"))
    pdfmetrics.registerFont(TTFont("Bold", font_dir / "arialbd.ttf"))
    normal = ParagraphStyle("Body", fontName="Body", fontSize=11, leading=15,
                            textColor=BLUE, spaceAfter=8)
    heading = ParagraphStyle("Head", parent=normal, fontName="Bold", fontSize=22, leading=26,
                             spaceAfter=14)
    small = ParagraphStyle("Small", parent=normal, fontSize=9, leading=12, textColor=GRAY)
    story = []

    def p(value, style=normal):
        story.append(Paragraph(value, style))

    def page(title):
        story.append(PageBreak())
        p(title, heading)

    def table(headers, data, widths):
        t = Table([headers, *data], colWidths=widths, hAlign="LEFT")
        t.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), "Body"),
            ("FONTNAME", (0, 0), (-1, 0), "Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("BACKGROUND", (0, 0), (-1, 0), BLUE),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#EDF2F7"), colors.white]),
            ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.extend([t, Spacer(1, 10)])

    def img(name, width):
        image = Image(OUT / name)
        ratio = image.imageHeight / image.imageWidth
        image.drawWidth, image.drawHeight = width, width * ratio
        return image

    p("Донской государственный технический университет", small)
    p("Искусственный интеллект в креативных технологиях", small)
    story.append(Spacer(1, 98))
    p("Лабораторная работа № 12", heading)
    p("Устойчивость обучения GAN", heading)
    p("Вариант 1. Одностороннее сглаживание меток при высокой скорости обучения")
    story.append(Spacer(1, 35))
    p("Выполнил Скрыпник Михаил Дмитриевич, группа МИК11")
    p(f"Дата эксперимента {plan['date_msk']}")

    page("1. План и паспорт эксперимента")
    p("Цель — воспроизвести отказ GAN при высокой скорости обучения и измерить, "
      "повышает ли одностороннее сглаживание меток охват синтетических сцен.")
    p(f"Гипотезы и допуски записаны {plan['date_msk']} до первого запуска "
      f"({runs[0]['started_msk'][11:19]} МСК).")
    for hypothesis in plan["hypotheses"]:
        p(hypothesis)
    p("Главная метрика — coverage. Допуски составляют 0,10 для coverage, 0,50 дБ "
      "для nn_psnr и 0,05 для diversity. Улучшение или ухудшение фиксируется, когда "
      "абсолютная разность средних одновременно превышает 2s и допуск. s — выборочное "
      "СКО пяти измерений A. Время приводится как ресурсная метрика.")
    p("В A обе сети обучаются с lr = 0,002 и Adam β₁ = 0,9, β₂ = 0,999. В B меняется "
      "только цель BCE для реальных сцен с 1,0 на 0,9. Для подделок цель D равна 0, "
      "для ненасыщающей потери G цель равна 1. Сглаживание ограничивает стимул D "
      "увеличивать логиты реальных сцен.")
    p("Общее для A и B: 1000 шагов, пакет 64, один шаг D на один шаг G, z = 32, "
      "BatchNorm в G. Набор «диск»: RGB 32×32, 4096 учебных и 1024 тестовых сцен, "
      "seed данных 7. Пять парных seed обучения 101–105. Метрики используют 1024 "
      "генерации с seed 1000 + seed обучения и BatchNorm по пакетным статистикам.")
    p(f"Windows, Python {env['python']}, PyTorch {env['torch']}, NumPy {env['numpy']}, "
      f"CPU, {env['threads']} потока. Локальный запуск библиотек ЛР 7 и ЛР 11 с "
      "конфигурациями варианта 1 из приложения А. Команды и версии сохранены в архиве.")

    page("2. Диагностика по шагам")
    p("Для seed 101 журнал содержит оценки D на обучающих пакетах перед обновлением D "
      "на шагах 1, 11, …, 991. В таблице оценки и потери усреднены по десяти наблюдениям "
      "в 100-шаговом окне перед снимком. Метрики рассчитаны на тестовых сценах после шага.")
    story.append(img("discriminator.png", 490))
    table(["Режим", "Шаг", "PSNR, дБ", "Coverage", "Diversity", "D(real)", "D(fake)", "L(G)", "L(D)"],
          [[d["mode"], d["step"], *(fmt(d[k]) for k in (*METRICS[:-1], *HISTORY))]
           for d in diagnostic], [46, 44, 60, 59, 57, 57, 57, 54, 54])
    da, db = (next(d for d in diagnostic if d["mode"] == mode and d["step"] == 1000)
              for mode in ("A", "B"))
    p(f"К концу обучения A оценки D(real) и D(fake) равны {fmt(da['d_real'])} "
      f"и {fmt(da['d_fake'])}, coverage составляет {fmt(da['coverage'])}. "
      "Дискриминатор уверенно разделяет реальные и сгенерированные сцены, а генератор "
      "не попадает в области тестовых дисков по критерию coverage. Это подтверждает "
      f"отказ A и согласуется с H1. В B оценки равны {fmt(db['d_real'])} и "
      f"{fmt(db['d_fake'])}. Разрыв сохраняется.")

    page("3. Образцы на одинаковых шагах")
    for step in plan["snapshots"]:
        p(f"Шаг {step} · seed 101 · слева A, справа B", small)
        story.append(Table([[img(f"A_101_step_{step}.png", 221),
                             img(f"B_101_step_{step}.png", 221)]], colWidths=[249, 249]))
    p("На каждом листе 32 образца. Входной шум для листов фиксирован (seed 1101).", small)

    page("4. Результаты по пяти seed")
    table(["Группа", "Seed", "PSNR, дБ", "Coverage", "Diversity", "Время, с"],
          [[r["mode"], r["seed"], *(fmt(r["metrics"][k]) for k in METRICS)] for r in runs],
          [75, 58, 90, 90, 90, 95])
    table(["Метрика", "A", "s(A)", "B", "Δ = B − A", "|Δ|/s", "> 2s", "Допуск"],
          [[r["metric"], *(fmt(r[k]) for k in ("A", "s", "B", "delta", "ratio")),
            "да" if r["over_2s"] else "нет", fmt(r["tolerance"])] for r in rows],
          [86, 56, 57, 56, 65, 58, 54, 66])
    p("nn_psnr — средний PSNR до ближайшей тестовой сцены. Coverage — доля тестовых сцен, "
      "чей радиус до двадцатого тестового соседа содержит генерацию. Diversity — отношение "
      "средних попарных расстояний в генерациях и тестовых сценах. Близость к 1 означает "
      "сходный масштаб разброса. Решение рассчитывается до округления.")
    p("Если s = 0 и Δ ≠ 0, отношение записывается как ∞. Если s = Δ = 0, отношение "
      "не определено, а проверка |Δ| > 2s даёт «нет». Правило 2s используется как "
      "учебный критерий сравнения с разбросом.", small)

    page("5. Анализ и вывод")
    p("Эталонные тестовые сцены", small)
    story.append(img("real.png", 312))
    story.append(Spacer(1, 10))
    review = (REPORTS / "visual_review.txt").read_text(encoding="utf-8").strip()
    for paragraph in review.split("\n\n"):
        p(paragraph)
    psnr, coverage, diversity, _ = rows
    p(f"Средний coverage A равен {fmt(coverage['A'], 5)}. "
      f"По coverage {coverage['verdict']} при пяти seed (Δ = {fmt(coverage['delta'], 5)}, "
      f"2s = {fmt(2*coverage['s'], 5)}, допуск 0,10). По nn_psnr {psnr['verdict']} "
      f"(Δ = {fmt(psnr['delta'])} дБ, допуск 0,50 дБ). H2 "
      f"{'подтверждается' if coverage['verdict'] == 'помог' else 'не подтверждается'}. "
      f"Изменение diversity равно "
      f"{fmt(diversity['delta'])} — H3 "
      f"{'подтверждается' if abs(diversity['delta']) <= 0.05 else 'отклоняется'}.")
    paired_psnr = [
        b["metrics"]["nn_psnr"] - a["metrics"]["nn_psnr"]
        for a, b in zip(runs[::2], runs[1::2])
    ]
    p("Парные разности nn_psnr (B − A) для seed 101–105 составили "
      + " / ".join(fmt(delta, 2) for delta in paired_psnr) + " дБ.")
    p("Рост nn_psnr показывает, что отдельные генерации приблизились к ближайшим "
      "тестовым сценам. Увеличение coverage оказалось меньше практического допуска. "
      "Сочетание этих результатов согласуется с листом B: чаще виден жёлтый объект, "
      "но разнообразие положений, размеров и фонов в тестовой выборке всё ещё покрыто слабо.")
    p(f"При переходе к B разность D(real) на seed 101 равна "
      f"{fmt(db['d_real']-da['d_real'])}, а разность D(fake) равна "
      f"{fmt(db['d_fake']-da['d_fake'])}. Одностороннее сглаживание меняет градиент BCE "
      "на реальных пакетах. Скорость оптимизации обеих сетей остаётся 0,002. "
      "Охват оценивает итог всех пяти запусков, включая различия между seed.")
    p("Область вывода ограничена синтетическими дисками, заданной архитектурой, 1000 шагами "
      "и пятью seed. Пиксельные расстояния чувствительны к фону и расположению объекта. "
      "Разнообразие может расти из-за артефактов. При малом охвате полезно смотреть "
      "nn_psnr и образцы вместе. Время зависит от аппаратуры и фоновой нагрузки.")
    verification = read(OUT / "verification.json")
    p(f"Три метрики пересчитаны по весам всех {len(verification['weights'])} генераторов. "
      + ("Отдельное переобучение A и B на seed 101 воспроизвело метрики и журнал D. "
         if "independent_repeat_seed_101" in verification else "")
      + "Артефакты и исходники входят в LR12_variant_1.zip. Веса генераторов сохранены "
      "отдельно.", small)

    page("6. Контрольные вопросы")
    for answer in [
        "1. При победе D реальные пакеты получают высокую оценку и подделки низкую. "
        "У обычной GAN в равновесии обе средние близки к 0,5. Достоверность диагноза "
        "проверяют метриками и образцами.",
        "2. Потеря G зависит от текущего D и формы цели. Низкая потеря возможна и при "
        "слабом дискриминаторе. Качество изображений измеряют на тестовой выборке.",
        "3. Падение охвата при прежнем PSNR характерно для коллапса мод. Отдельные "
        "генерации остаются похожими на реальные, но представляют меньшую долю сцен.",
        "4. В WGAN-GP критик выдаёт неограниченную оценку. Используются разность средних "
        "оценок и штраф за отклонение нормы градиента на интерполяциях от 1. Методичка "
        "также меняет скорости, параметры Adam и число шагов критика.",
        "5. Цель 0,9 ограничивает рост логитов реальных сцен. Ноль для подделок "
        "сохраняет сигнал, который побуждает D отвергать области с одними генерациями.",
        "6. В режиме 1 нарушен масштаб шагов оптимизатора. В режиме 5 малый набор "
        "и повторные шаги D способствуют переобучению. Снижение уверенности D может "
        "по-разному действовать на эти причины.",
        "7. Записать «эффект не найден». Одинаковый знак по пяти seed сам по себе "
        "недостаточен при порогах 2s и практического допуска.",
        "8. Использовать одинаковые seed в A и B, выписать парные разности и сопоставить "
        "разность средних с разбросом A и заранее заданным допуском.",
        "9. При равном числе шагов сравниваются одинаковые бюджеты обновлений G. "
        "Разница в длительности обучения могла бы повлиять на измеренный эффект.",
        "10. Указать набор, неисправный режим, архитектуру, 1000 шагов, пять seed и "
        "ограничения пиксельных метрик. Для переноса вывода потребуются отдельные серии.",
    ]:
        p(answer)
    p("Источник методики — «Лабораторная работа № 12. Устойчивость обучения GAN», "
      "разделы 2, 5, 8, 9 и приложения А, Б. Генератор сцен и метрики взяты из ЛР 7 и ЛР 11.", small)

    def footer(canvas, doc):
        canvas.setFont("Body", 9)
        canvas.setFillColor(GRAY)
        canvas.drawString(48, 34, "ЛР 12  /  Вариант 1")
        canvas.drawRightString(A4[0] - 48, 34, str(doc.page))

    doc = SimpleDocTemplate(str(PDF), pagesize=A4, topMargin=46, bottomMargin=50,
                            leftMargin=48, rightMargin=48, title="ЛР 12. Устойчивость обучения GAN",
                            author="Скрыпник Михаил Дмитриевич")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)


def main():
    plan = read(ROOT / "preregistration.json")
    env = read(OUT / "environment.json")
    runs = [read(OUT / f"{m}_{s}.json") for s in plan["seeds"] for m in "AB"]
    assert len({(r["mode"], r["seed"]) for r in runs}) == 10
    changes = {k for k in env["configs"]["A"] if env["configs"]["A"][k] != env["configs"]["B"][k]}
    assert changes == {"smooth"}
    assert all(math.isfinite(v) for r in runs for v in r["metrics"].values())
    rows, diagnostic = collect(plan, runs)
    render(plan, env, runs, rows, diagnostic)
    files = sorted([*ROOT.glob("*.py"), *ROOT.glob("*.md"), ROOT / "preregistration.json",
                    ROOT / "requirements-lock.txt", *REPORTS.glob("*"),
                    *(p for p in OUT.iterdir() if p.suffix in {".json", ".png", ".csv"})])
    manifest = OUT / "SHA256SUMS.txt"
    manifest.write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  "
                                f"{p.relative_to(ROOT).as_posix()}\n" for p in files), encoding="utf-8")
    with ZipFile(OUT / "LR12_variant_1.zip", "w", ZIP_DEFLATED) as archive:
        for p in [*files, manifest]:
            archive.write(p, p.relative_to(ROOT))


if __name__ == "__main__":
    main()
