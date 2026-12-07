"""ЛР 14, вариант 1. Формулы и параметры из приложения А методички."""

import csv
import hashlib
import json
import os
import platform
from datetime import datetime
from pathlib import Path
from time import perf_counter

import numpy as np
import PIL
import torch
import torch.nn.functional as F
import torchvision
from PIL import Image, ImageOps
from torchvision.models import VGG19_Weights, vgg19

ROOT = Path(__file__).resolve().parent
STYLE = {"relu1_1": 1, "relu2_1": 6, "relu3_1": 11, "relu4_1": 20, "relu5_1": 29}
CONTENT_LAYER = "relu4_2"
LAYERS = {**STYLE, CONTENT_LAYER: 22}
MEAN = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)
YIQ = torch.tensor([[0.299, 0.587, 0.114], [0.596, -0.274, -0.322], [0.211, -0.523, 0.312]])
SIZE, STEPS, SEED, SCALE = 192, 40, 101, 1e4
TOL = dict(content_dist=0.03, style_dist=0.03, ssim=0.03, color_dist=0.005, seconds=5)


def load(path):
    with Image.open(path) as source:
        image = source.convert("RGB")
    w, h = image.size
    scale = SIZE / min(w, h)
    image = image.resize((round(w * scale), round(h * scale)), Image.Resampling.LANCZOS)
    left, top = (image.width - SIZE) // 2, (image.height - SIZE) // 2
    image = image.crop((left, top, left + SIZE, top + SIZE))
    return torch.from_numpy(np.asarray(image, dtype=np.float32) / 255).permute(2, 0, 1)[None].contiguous()


def pixels(x):
    return (x.detach().clamp(0, 1)[0].permute(1, 2, 0).numpy() * 255).round().astype(np.uint8)


def features(net, x, names):
    want = {LAYERS[name]: name for name in names}
    last = max(want)
    result = {}
    x = (x - MEAN) / STD
    for i, layer in enumerate(net):
        x = layer(x)
        if i in want:
            result[want[i]] = x
        if i == last:
            break
    return result


def gram(f):
    _, channels, h, w = f.shape
    m = f.reshape(channels, h * w)
    return (m @ m.T) / (channels * h * w)


def ssim(ya, yb):
    g = torch.exp(-((torch.arange(11) - 5) ** 2) / (2 * 1.5**2))
    g = g / g.sum()
    k = (g[:, None] @ g[None, :])[None, None]

    def filter_window(t):
        return F.conv2d(t, k)

    ma, mb = filter_window(ya), filter_window(yb)
    va = filter_window(ya * ya) - ma**2
    vb = filter_window(yb * yb) - mb**2
    cov = filter_window(ya * yb) - ma * mb
    c1, c2 = 0.01**2, 0.03**2
    return float((((2 * ma * mb + c1) * (2 * cov + c2)) /
                  ((ma**2 + mb**2 + c1) * (va + vb + c2))).mean())


@torch.no_grad()
def metrics(net, out, content, style, target_content, target_grams):
    fo = features(net, out, LAYERS)
    cd = (fo[CONTENT_LAYER] - target_content).norm() / target_content.norm()
    sd = sum((gram(fo[n]) - ref).norm() / ref.norm() for n, ref in target_grams.items()) / len(STYLE)
    yo, yc, ys = (torch.einsum("ij,bjhw->bihw", YIQ, z) for z in (out, content, style))
    color = (yo[:, 1:].mean((2, 3)) - ys[:, 1:].mean((2, 3))).norm()
    return dict(content_dist=float(cd), style_dist=float(sd), ssim=ssim(yo[:, :1], yc[:, :1]),
                color_dist=float(color))


def run(net, content, style, ratio, output):
    torch.manual_seed(SEED)
    start = perf_counter()
    with torch.no_grad():
        target_content = features(net, content, (CONTENT_LAYER,))[CONTENT_LAYER]
        target_grams = {n: gram(f) for n, f in features(net, style, STYLE).items()}

    x = content.clone().requires_grad_(True)
    opt = torch.optim.LBFGS([x], lr=1.0, max_iter=STEPS, history_size=50, line_search_fn="strong_wolfe")
    history = []

    def losses(fs):
        lc = 0.5 * (fs[CONTENT_LAYER] - target_content).square().sum()
        ls = sum(0.25 / len(STYLE) * (gram(fs[n]) - ref).square().sum()
                 for n, ref in target_grams.items())
        return lc, ls

    def closure():
        opt.zero_grad()
        lc, ls = losses(features(net, x, LAYERS))
        total = ratio * lc + ls * SCALE
        total.backward()
        history.append(dict(content=lc.item(), style_scaled=ls.item() * SCALE, total=total.item()))
        return total

    opt.step(closure)
    out = x.detach().clamp(0, 1)
    seconds = perf_counter() - start
    values = metrics(net, out, content, style, target_content, target_grams)
    rgb = pixels(out)
    Image.fromarray(rgb).save(output)
    with Image.open(output) as saved:
        assert saved.tobytes() == rgb.tobytes()
    return dict(**values, seconds=seconds, evaluations=len(history),
                iterations=opt.state[x]["n_iter"], ratio=ratio,
                sha256_pixels=hashlib.sha256(rgb.tobytes()).hexdigest(), losses=history)


def main():
    started_at = datetime.now().astimezone().isoformat()
    torch.set_num_threads(int(os.environ.get("LAB_THREADS", "4")))
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(SEED)
    weights = VGG19_Weights.IMAGENET1K_V1
    weights_dir = ROOT / ".cache"
    local_weights = weights_dir / "vgg19-dcbb9e9d.pth"
    if local_weights.exists():
        with local_weights.open("rb") as stream:
            weight_hash = hashlib.file_digest(stream, "sha256").hexdigest()
        if weight_hash != "dcbb9e9dad569fff7a846263a77324fc34978fea2bfb039c012d710e1776ae44":
            raise ValueError("SHA-256 весов VGG19 не совпал")
        model = vgg19(weights=None, init_weights=False)
        model.load_state_dict(torch.load(local_weights, map_location="cpu", weights_only=True))
    else:
        model = vgg19(weights=weights, progress=True)
        path = Path(torch.hub.get_dir()) / "checkpoints" / local_weights.name
        with path.open("rb") as stream:
            weight_hash = hashlib.file_digest(stream, "sha256").hexdigest()
    net = model.features[:30].eval().requires_grad_(False)
    del model
    cpath, spath = ROOT / "data/content_c1.png", ROOT / "data/style_hokusai.jpg"
    content, style = load(cpath), load(spath)
    with torch.no_grad():
        features(net, content, LAYERS)
    dest = ROOT / "out14"
    dest.mkdir(exist_ok=True)
    Image.fromarray(pixels(content)).save(dest / "content.png")
    Image.fromarray(pixels(style)).save(dest / "style.png")
    results = {}
    for name, ratio in (("A", 0.01), ("B", 0.001), ("A_repeat", 0.01)):
        results[name] = run(net, content, style, ratio, dest / f"{name}.png")
        print(name, {k: v for k, v in results[name].items() if k != "losses"}, flush=True)

    repeat_ok = results["A"]["sha256_pixels"] == results["A_repeat"]["sha256_pixels"]
    comparison = []
    for key, limit in TOL.items():
        a, b = results["A"][key], results["B"][key]
        comparison.append(dict(metric=key, A=a, B=b, delta=b-a, tolerance=limit,
                               exceeds=abs(b-a) > limit))
    with (dest / "metrics.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=comparison[0])
        writer.writeheader()
        writer.writerows(comparison)
    manifest = json.loads((ROOT / "data/content_manifest.json").read_text(encoding="utf-8-sig"))
    inputs = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in (cpath, spath)}
    assert inputs[cpath.name] == manifest["sha256"]
    passport = dict(
        variant=1, started_at=started_at, finished_at=datetime.now().astimezone().isoformat(),
        platform=platform.platform(), cpu=platform.processor(), python=platform.python_version(),
        torch=torch.__version__, torchvision=torchvision.__version__, numpy=np.__version__,
        pillow=PIL.__version__, device="cpu", threads=torch.get_num_threads(), deterministic=True,
        weights=str(weights), weights_url=weights.url, weights_sha256=weight_hash,
        input_sha256=inputs, content_origin=manifest, size=SIZE, seed=SEED, style_scale=SCALE,
        optimizer="L-BFGS strong_wolfe", lr=1.0, history_size=50, max_iter=STEPS,
        content_layer=CONTENT_LAYER, style_layers=list(STYLE), layer_weights=1 / len(STYLE),
        crop="LANCZOS, short side 192, center square", init="content", color="full",
        normalization=dict(mean=MEAN.flatten().tolist(), std=STD.flatten().tolist()),
        results=results, repeat_pixel_sha256_match=repeat_ok,
    )
    (dest / "passport.json").write_text(json.dumps(passport, ensure_ascii=False, indent=2), encoding="utf-8")
    sheet = Image.new("RGB", (4 * SIZE + 3 * 8, SIZE), "white")
    for i, name in enumerate(("content", "A", "B", "style")):
        with Image.open(dest / f"{name}.png") as panel:
            sheet.paste(panel, (i * (SIZE + 8), 0))
    sheet.save(dest / "comparison.png")
    print(f"Repeat pixel SHA-256 match: {repeat_ok}", flush=True)
    assert repeat_ok


if __name__ == "__main__":
    main()
