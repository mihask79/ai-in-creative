import csv
import hashlib
import json
import platform
import statistics
import time
from importlib.metadata import version
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import torch

from train import CONFIG, OUT, POOL, STEPS, scenes

SEEDS = range(101, 106)
SIZES = (125, 250, 500, 1000, 2000)
WEIGHTS = "pt_inception-2015-12-05-6726825d.pth"


def fid(real, fake):
    mean_r, mean_g = real.mean(0), fake.mean(0)
    r = (real - mean_r) / np.sqrt(len(real) - 1)
    g = (fake - mean_g) / np.sqrt(len(fake) - 1)
    # Singular values of r @ g.T are the square roots of the nonzero
    # eigenvalues of sqrt(C_real) @ C_fake @ sqrt(C_real).
    cross = np.linalg.svd(r @ g.T, compute_uv=False).sum()
    return float((mean_r - mean_g) @ (mean_r - mean_g) + (r * r).sum() + (g * g).sum() - 2*cross)


def kid(real, fake):
    d = real.shape[1]
    rr = (real @ real.T / d + 1)**3
    gg = (fake @ fake.T / d + 1)**3
    rg = (real @ fake.T / d + 1)**3
    nr, ng = len(real), len(fake)
    return float(1000 * ((rr.sum()-rr.trace())/(nr*(nr-1)) +
                         (gg.sum()-gg.trace())/(ng*(ng-1)) - 2*rg.mean()))


def select(real, fake, n, seed):
    rng = np.random.default_rng(seed)
    return real[rng.choice(len(real), n, replace=False)], fake[rng.choice(len(fake), n, replace=False)]


def measure(real, fake, n, seed):
    r, g = select(real, fake, n, seed)
    started = time.perf_counter()
    value = fid(r, g)
    seconds = time.perf_counter() - started
    rng = np.random.default_rng(seed)
    smaller = (n//4, n//2)
    sub_fids = [fid(r[rng.choice(n, s, replace=False)], g[rng.choice(n, s, replace=False)])
                for s in smaller]
    intercept = np.polyfit(1 / np.array((*smaller, n)), [*sub_fids, value], 1)[1]
    return dict(n=n, seed=seed, fid=value, fid_inf=float(intercept),
                kid=kid(r[:1000], g[:1000]), seconds=seconds)


def moments(values):
    return dict(mean=statistics.mean(values), sd=statistics.stdev(values))


def save_csv(name, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def plot_curve(curve):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
    fig, ax = plt.subplots(figsize=(7.1, 3.45), layout="constrained")
    ax.errorbar(SIZES, [curve[n]["mean"] for n in SIZES], yerr=[curve[n]["sd"] for n in SIZES],
                color="#125b79", marker="o", capsize=5, linewidth=1.6)
    ax.set(xscale="log", xlabel="Изображений с каждой стороны (N)", ylabel="FID",
           title="base_3000 · среднее ± выборочное SD, 5 подвыборок")
    ax.set_xticks(SIZES, [str(n) for n in SIZES])
    ax.minorticks_off()
    ax.grid(axis="y", alpha=.28)
    fig.savefig(OUT / "fid_vs_n.png", dpi=180)
    plt.close(fig)

def sample_sheet():
    with np.load(OUT / "gen13_disc.npz") as pools:
        _, test, *_ = scenes.dataset("disc")
        panels = [(f"{step} шагов", pools[f"base_{step}"][:16]) for step in STEPS]
        fake = pools["base_3000"]
        for n in (500, 2000):
            _, subset = select(np.arange(POOL), fake, n, 101)
            panels.append((f"N={n}, seed 101", subset[:32]))
        panels.append(("Реальные тестовые сцены", (test[:16]*255).round().byte().numpy()))
    font = ImageFont.truetype("arial.ttf", 17)
    grid = Image.new("RGB", (850, 630), "#eef3f6")
    draw = ImageDraw.Draw(grid)
    for index, (label, images) in enumerate(panels):
        x0 = 12 + (index % 2)*425
        y0 = 8 + (index//2)*155
        draw.text((x0, y0), label, font=font, fill="#142e3d")
        for j, pixels in enumerate(images):
            cols = 8
            size = 30 if len(images) == 32 else 48
            thumb = Image.fromarray(pixels.transpose(1, 2, 0)).resize((size, size), Image.Resampling.NEAREST)
            grid.paste(thumb, (x0 + (j % cols)*(size+2), y0 + 26 + (j//cols)*(size+2)))
    grid.save(OUT / "samples.png")


def main():
    np.testing.assert_allclose(fid(np.array([[0., 0], [1, 1]]), np.array([[2., 3], [3, 4]])), 13)
    rng = np.random.default_rng(2026)
    real, fake = (rng.standard_normal((2000, 2048)) for _ in range(2))
    check = {n: fid(real[:n], fake[:n]) for n in (500, 2000)}
    assert check[500] > check[2000] > 0
    print("Gaussian d=2048, same N(0,I):", check, flush=True)

    with np.load(OUT / "feat13_disc.npz") as file:
        features = {key: file[key].astype(np.float64) for key in file.files}
    real = features["real_train_bilinear"]
    fake = features["base_3000_bilinear"]
    assert real.shape == fake.shape == (POOL, 2048)
    rows = [measure(real, fake, n, seed) for n in (500, 2000) for seed in SEEDS]
    save_csv("metrics_by_seed.csv", rows)
    summary = {}
    for key in ("fid", "fid_inf", "kid", "seconds"):
        a = moments([r[key] for r in rows[:5]])
        b = moments([r[key] for r in rows[5:]])
        delta = b["mean"] - a["mean"]
        summary[key] = dict(A=a, B=b, delta=delta, ratio=abs(delta)/a["sd"],
                            above_2s=abs(delta) > 2*a["sd"])

    measured = {(r["n"], r["seed"]): r["fid"] for r in rows}
    curve_rows = []
    for n in SIZES:
        for seed in SEEDS:
            value = measured[n, seed] if (n, seed) in measured else fid(*select(real, fake, n, seed))
            curve_rows.append(dict(n=n, seed=seed, fid=value))
    save_csv("fid_vs_n.csv", curve_rows)
    curve = {n: moments([r["fid"] for r in curve_rows if r["n"] == n]) for n in SIZES}

    stages_rows = [dict(step=step, seed=seed, fid=fid(*select(real, features[f"base_{step}_bilinear"], 1000, seed)))
                   for step in STEPS for seed in SEEDS]
    save_csv("stages.csv", stages_rows)
    stages = {step: moments([r["fid"] for r in stages_rows if r["step"] == step]) for step in STEPS}

    path = Path(torch.hub.get_dir()) / "checkpoints" / WEIGHTS
    passport = dict(platform=platform.platform(), python=platform.python_version(), torch=torch.__version__,
                    torchvision=version("torchvision"), pytorch_fid=version("pytorch-fid"), numpy=np.__version__,
                    device="CPU", threads=torch.get_num_threads(), block="pool3", dimension=2048,
                    resize="bilinear 32×32 → 299×299, align_corners=False, antialias=False",
                    normalization="[0,1] → [-1,1]", real_reference="first 2048 training images",
                    seeds=list(SEEDS), training_seed=101, scene_seed=7, gaussian_seed=2026,
                    sizes=list(SIZES), pools={k: list(f.shape) for k,f in features.items()}, gan=CONFIG,
                    weights=WEIGHTS, weights_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    result = dict(gaussian=check, metrics=summary, curve=curve, stages=stages, passport=passport)
    (OUT / "results.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    plot_curve(curve)
    sample_sheet()
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
