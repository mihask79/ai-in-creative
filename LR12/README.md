# ЛР 12. Устойчивость обучения GAN

Скрыпник Михаил Дмитриевич, МИК11. Вариант 1 выбран по предыдущим работам. Сравниваются неисправный режим с высокой скоростью обучения и тот же режим с односторонним сглаживанием меток.

- [Отчёт PDF](reports/ЛР12_Отчет_вариант_1.pdf)
- [Архив для сдачи](artifacts/LR12_variant_1.zip)
- [Результаты по seed](artifacts/metrics_by_seed.csv) и [сводка](artifacts/summary.json)
- [График оценок D](artifacts/discriminator.png), [полный журнал оценок](artifacts/discriminator_log.csv), [метрики на снимках](artifacts/snapshots.csv)
- [Гипотезы и допуски](preregistration.json), [паспорт среды](artifacts/environment.json), [журнал запусков](reports/training_log.txt)
- [Образцы A](artifacts/A_101_step_1000.png), [образцы B](artifacts/B_101_step_1000.png), [эталон](artifacts/real.png)

Запуск в PowerShell из папки LR12 с Python 3.11. Сценарий использует CPU и четыре потока. Для независимого повторения запустите в отдельной копии без папки `artifacts` или перенесите её в другое место. В той же папке завершённые запуски пропускаются.

```powershell
uv venv .venv --python 3.11
uv pip install --python .venv/Scripts/python.exe -r requirements-lock.txt --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match
$env:LAB_THREADS = '4'
.\.venv\Scripts\python.exe -u experiment.py | Tee-Object -FilePath reports/training_log.txt
.\.venv\Scripts\python.exe verify.py
.\.venv\Scripts\python.exe report.py
```

Для ЛР 13 локально сохранены веса десяти генераторов в `artifacts/A_101.pt` … `artifacts/B_105.pt`. Для загрузки используйте `Gen` из `lab11_lib.py` и конфигурацию из `environment.json`. PDF-отчёт собирается на Windows со шрифтами Arial. Архив содержит данные, код, исходные параметры и отчёт.
