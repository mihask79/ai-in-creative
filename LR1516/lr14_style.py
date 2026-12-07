"""ЛР 14, вариант 1. Формулы и параметры из приложения А методички."""

import hashlib
from time import perf_counter

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

STYLE = {"relu1_1": 1, "relu2_1": 6, "relu3_1": 11, "relu4_1": 20, "relu5_1": 29}
CONTENT_LAYER = "relu4_2"
LAYERS = {**STYLE, CONTENT_LAYER: 22}
MEAN = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)
YIQ = torch.tensor([[0.299, 0.587, 0.114], [0.596, -0.274, -0.322], [0.211, -0.523, 0.312]])
SIZE, STEPS, SEED, SCALE = 192, 40, 101, 1e4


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
    return dict(**values, output=out, seconds=seconds, evaluations=len(history),
                iterations=opt.state[x]["n_iter"], ratio=ratio,
                sha256_pixels=hashlib.sha256(rgb.tobytes()).hexdigest(), losses=history)
