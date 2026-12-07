# ЛР 13. Оценка изображений с помощью FID

Скрыпник Михаил Дмитриевич, МИК11. Вариант 1 выбран по предыдущим работам. Одна базовая GAN, сцены «диск», по 500 и 2000 реальных и сгенерированных изображений.

- [Отчёт PDF](reports/ЛР13_Отчет_вариант_1.pdf)
- [Архив для сдачи](artifacts/LR13_variant_1.zip)
- [Паспорт и сводка](artifacts/results.json), [измерения по seed](artifacts/metrics_by_seed.csv)
- [График FID от N](artifacts/fid_vs_n.png), [точки графика](artifacts/fid_vs_n.csv), [FID по стадиям](artifacts/stages.csv)
- [Образцы](artifacts/samples.png), [гипотезы до запуска](preregistration.json)

Расчёт выполнен локально на Windows с CPU. Код подготовки охватывает пулы варианта 1 и четыре стадии базовой GAN. Набор из 4096 синтетических сцен формируется программно. При первом запуске извлечения признаков скачиваются официальные веса Inception из репозитория pytorch-fid (~91 МБ). Измеренное время FID зависит от размера матриц и процессора.

Из папки LR13 в PowerShell с Python 3.11:

```powershell
uv venv .venv --python 3.11
uv pip install --python .venv/Scripts/python.exe -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match
$env:LAB_THREADS = '4'
$env:OPENBLAS_NUM_THREADS = '4'
$env:TORCH_HOME = "$PWD/.cache/torch"
.\.venv\Scripts\python.exe -u train.py | Tee-Object reports/training_log.txt
.\.venv\Scripts\python.exe -u extract.py | Tee-Object reports/features_log.txt
.\.venv\Scripts\python.exe -u calculate.py | Tee-Object reports/calculation_log.txt
.\.venv\Scripts\python.exe -u verify.py
.\.venv\Scripts\python.exe report.py
```

`artifacts/gen13_disc.npz` содержит изображения четырёх стадий. `artifacts/feat13_disc.npz` содержит готовые признаки всех пулов. `extract.py` сохраняет промежуточные `part13_*.npy` для возобновления расчёта. Для независимого повторения полной подготовки начните с пустой папки `artifacts/`; для повторения метрик достаточно двух NPZ из архива и указанной версии весов в кэше. Скрипту PDF нужны шрифты Arial из Windows.
