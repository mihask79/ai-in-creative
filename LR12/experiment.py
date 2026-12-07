"""ЛР 12, вариант 1. Десять обучений и сохранение диагностики и весов G."""
import copy
import json
import os
import platform
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

os.environ["CUDA_VISIBLE_DEVICES"] = "-1"

import numpy as np
import torch
from PIL import Image

import lab07_lib as scenes
import lab11_lib as gan

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "artifacts"
PLAN = json.loads((ROOT / "preregistration.json").read_text(encoding="utf-8"))
MSK = timezone(timedelta(hours=3))
A = dict(gan.BASE, steps=PLAN["steps"], lr_g=0.002, lr_d=0.002, beta1=0.9)
CONFIGS = {"A": A, "B": dict(A, smooth=0.9)}


def save_json(path, obj):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                    encoding="utf-8")
    temp.replace(path)


def save_grid(path, batch):
    pixels = batch.permute(0, 2, 3, 1).mul(255).round().byte().numpy()
    grid = Image.new("RGB", (8 * 34 - 2, 4 * 34 - 2), "white")
    for i, frame in enumerate(pixels):
        grid.paste(Image.fromarray(frame), (i % 8 * 34, i // 8 * 34))
    grid.save(path)


def train(mode, cfg, kind, seed, train_images):
    snapshots = {}
    evaluation_seconds = 0.0
    tag = f"{mode}_{seed}"

    def snapshot(step, model):
        nonlocal evaluation_seconds
        start = time.perf_counter()
        # sample() uses batch statistics. Keep the training model's buffers untouched.
        generator = copy.deepcopy(model)
        snapshots[step] = gan.metrics(generator, kind, seed)
        save_grid(OUT / f"{tag}_step_{step}.png", gan.sample(generator, 32, 1101))
        evaluation_seconds += time.perf_counter() - start

    started = datetime.now(MSK).isoformat(timespec="seconds")
    print(f"{started} START {tag}", flush=True)
    start = time.perf_counter()
    steps = PLAN["snapshots"] if seed == 101 else ()
    generator, hist = gan.train_gan(train_images[:cfg["n_train"]], cfg, seed, steps, snapshot)
    seconds = time.perf_counter() - start - evaluation_seconds
    weights = OUT / f"{tag}.pt"
    torch.save(generator.state_dict(), weights.with_suffix(".tmp"))
    weights.with_suffix(".tmp").replace(weights)
    metrics = gan.metrics(generator, kind, seed)
    assert 0 <= metrics["coverage"] <= 1 and len(hist["d_real"]) == cfg["steps"] // 10
    result = dict(mode=mode, seed=seed, started_msk=started,
                  metrics=dict(metrics, seconds=seconds), history=hist, snapshots=snapshots)
    save_json(OUT / f"{tag}.json", result)
    print(f"DONE {tag} {result['metrics']}", flush=True)


def main():
    OUT.mkdir(exist_ok=True)
    kind = PLAN["dataset"]
    train_images, test_images, *_ = scenes.dataset(kind)
    environment = dict(python=platform.python_version(), torch=torch.__version__,
                       numpy=np.__version__, platform=platform.platform(), device=gan.DEVICE,
                       threads=torch.get_num_threads(), train_size=len(train_images),
                       test_size=len(test_images), data_seed=7, configs=CONFIGS)
    path = OUT / "environment.json"
    if path.exists() and json.loads(path.read_text(encoding="utf-8")) != environment:
        raise RuntimeError("Для изменённой конфигурации нужна отдельная папка эксперимента.")
    save_json(path, environment)
    save_grid(OUT / "real.png", test_images[:32])
    for seed in PLAN["seeds"]:
        for mode, cfg in CONFIGS.items():
            if not (OUT / f"{mode}_{seed}.json").exists():
                train(mode, cfg, kind, seed, train_images)


if __name__ == "__main__":
    main()
