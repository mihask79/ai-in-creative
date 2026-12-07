# ЛР 14. Перенос художественного стиля

Скрыпник Михаил Дмитриевич, МИК11. Вариант 1 принят по предыдущим работам. Содержание — афиша фестиваля робототехники, стиль — «Большая волна в Канагаве» Кацусики Хокусая. Режимы A и B различаются отношением α/β: 0,01 и 0,001.

- [Отчёт PDF](reports/ЛР14_Отчет_вариант_1.pdf)
- [Архив для сдачи](LR14_variant_1.zip)
- [Лист сравнения](out14/comparison.png), [метрики](out14/metrics.csv), [паспорт и журнал потерь](out14/passport.json)
- [Гипотезы и допуски до запуска](preregistration.md), [журнал выполнения](reports/experiment_log.txt)

## Источники

Афиша `content_c1.png` взята из базового режима ЛР 6 (`LR06/artifacts/A_101/result.png`). Это бриф 1 ЛР 5, seed 101, 512×512, один шаг, guidance 0.0, SD Turbo. Параметры, точный запрос и SHA-256 исходника сохранены в [манифесте](data/content_manifest.json). Ревизия модели `b261bac6fd2cf515557d5d0707481eafa0485ec2`, файл лицензии модели — Stability AI Community License. [Карточка модели на зафиксированной ревизии](https://huggingface.co/stabilityai/sd-turbo/tree/b261bac6fd2cf515557d5d0707481eafa0485ec2)

`style_hokusai.jpg` — цифровая репродукция гравюры Кацусики Хокусая «Большая волна в Канагаве», ок. 1830–1832, 960 × 645 px. Wikimedia Commons указывает статус «общественное достояние». [Страница репродукции](https://commons.wikimedia.org/wiki/File:Tsunami_by_hokusai_19th_century.jpg)

## Повтор запуска

Из папки LR14 с Python 3.11:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:LAB_THREADS = '4'
.\.venv\Scripts\python.exe -u run14.py
.\.venv\Scripts\python.exe report.py
```

Для первого запуска нужны официальные веса VGG19 IMAGENET1K_V1 (574,7 МБ). Можно положить файл `vgg19-dcbb9e9d.pth` в папку `.cache` работы, либо torchvision загрузит веса в свой кэш. В архив входят исходные изображения. Вторичный запуск генерации SD Turbo не требуется. SHA-256 сравнивается по 8-битным пикселям RGB, время измеряется после прогрева и включает подготовку целевых признаков и оптимизацию.
