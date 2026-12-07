"""Generate, style and evaluate paired poster series on a local CPU."""
import argparse
import csv
import hashlib
import json
import os
import platform
import random
from datetime import datetime, timedelta, timezone
from importlib.metadata import version
from statistics import mean
from time import perf_counter

from protocol import BRIEF, ROOT, SEEDS, THEMES, file_hash, prompts, save_json

os.environ.setdefault("HF_HOME", str(ROOT / ".cache/huggingface"))
os.environ.setdefault("HF_HUB_DISABLE_IMPLICIT_TOKEN", "1")
os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "180")

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont
from torchvision.models import VGG19_Weights
from torchvision.models.vgg import cfgs, make_layers

import lr14_style as style

MODEL = "stabilityai/sd-turbo"
REVISION = "b261bac6fd2cf515557d5d0707481eafa0485ec2"
CLIP = "openai/clip-vit-large-patch14"
CLIP_REV = "32bd64288804d66eefd0ccbe215aa642df71cc41"
VGG_HASH = "dcbb9e9dad569fff7a846263a77324fc34978fea2bfb039c012d710e1776ae44"
STYLE_PATH = ROOT / "data/style_hokusai.jpg"
THREADS = 4
RATIO = 0.01
MARKING = "Создано с применением ИИ"


def now():
    return datetime.now(timezone(timedelta(hours=3))).isoformat()


def read_rgb(path):
    with Image.open(path) as im:
        return im.convert("RGB")


def pixel_hash(image):
    return hashlib.sha256(image.tobytes()).hexdigest()


def tensor(image):
    arr = np.asarray(image.resize((style.SIZE,) * 2, Image.Resampling.LANCZOS), dtype=np.float32)
    return torch.from_numpy(arr / 255).permute(2, 0, 1)[None].contiguous()


def unsharp(x):
    g = torch.exp(-0.5 * torch.arange(-3, 4).square())
    g /= g.sum()
    kernel = (g[:, None] * g[None, :]).expand(3, 1, 7, 7)
    blur = F.conv2d(F.pad(x, (3,) * 4, mode="reflect"), kernel, groups=3)
    return (x + (x - blur)).clamp(0, 1)


def edge(x):
    y = torch.einsum("ij,bjhw->bihw", style.YIQ[:1], x)
    k = torch.tensor([[-1., 0, 1], [-2, 0, 2], [-1, 0, 1]]).view(1, 1, 3, 3)
    dx, dy = F.conv2d(y, k), F.conv2d(y, k.transpose(2, 3))
    return float((dx.square() + dy.square()).sqrt().mean() / 8)


def load_generator(offline):
    from diffusers import AutoPipelineForText2Image

    pipe = AutoPipelineForText2Image.from_pretrained(
        MODEL, revision=REVISION, variant="fp16", torch_dtype=torch.float32,
        use_safetensors=True, local_files_only=offline,
    )
    pipe.enable_attention_slicing()
    pipe.set_progress_bar_config(disable=True)
    return pipe


def generate(pipe, prompt, seed):
    return pipe(
        prompt=prompt, generator=torch.Generator("cpu").manual_seed(seed),
        num_inference_steps=1, guidance_scale=0, height=512, width=512,
    ).images[0].convert("RGB")


def load_vgg(weights, offline):
    if weights.is_file():
        if file_hash(weights) != VGG_HASH:
            raise ValueError(f"VGG19 SHA-256 mismatch: {weights}")
        state = torch.load(weights, map_location="cpu", weights_only=True)
    else:
        if offline:
            raise FileNotFoundError(weights)
        state = VGG19_Weights.IMAGENET1K_V1.get_state_dict(progress=True, check_hash=True)
    net = make_layers(cfgs["E"])[:30]
    net.load_state_dict({key: state[f"features.{key}"] for key in net.state_dict()})
    return net.eval().requires_grad_(False)


def stylize(net, reference, image, dest, tag):
    start = perf_counter()
    content = tensor(image)
    info = style.run(net, content, reference, RATIO, dest / f"{tag}_styled.png")
    styled = read_rgb(dest / f"{tag}_styled.png")
    final = Image.fromarray(style.pixels(unsharp(info["output"])))
    final.save(dest / f"{tag}_final.png")
    return {
        "style_s": info["seconds"],
        "style_and_post_s": perf_counter() - start,
        "iterations": info["iterations"],
        "closure_evaluations": info["evaluations"],
        "styled_sha256": pixel_hash(styled),
        "final_sha256": pixel_hash(final),
    }


@torch.no_grad()
def evaluate_style(net, reference, entries, dest):
    grams = {name: style.gram(value) for name, value in style.features(net, reference, style.STYLE).items()}
    for row in entries:
        tag = row["image"]
        raw = tensor(read_rgb(dest / f"{tag}_raw.png"))
        final = tensor(read_rgb(dest / f"{tag}_final.png"))
        target = style.features(net, raw, (style.CONTENT_LAYER,))[style.CONTENT_LAYER]
        result = style.metrics(net, final, raw, reference, target, grams)
        row.update(content_dist=result["content_dist"], style_dist=result["style_dist"], edge_final=edge(final))


@torch.no_grad()
def evaluate_clip(entries, dest, offline):
    from transformers import CLIPModel, CLIPProcessor

    model = CLIPModel.from_pretrained(CLIP, revision=CLIP_REV, use_safetensors=True, local_files_only=offline).eval()
    proc = CLIPProcessor.from_pretrained(CLIP, revision=CLIP_REV, local_files_only=offline)
    texts = F.normalize(model.get_text_features(
        **proc(text=[BRIEF, *THEMES], padding=True, return_tensors="pt")
    ))
    diversity = {key: {} for key in "AB"}
    for stage in ("raw", "styled", "final"):
        for series in "AB":
            group = [row for row in entries if row["image"].startswith(series)]
            images = [read_rgb(dest / f"{row['image']}_{stage}.png") for row in group]
            vec = F.normalize(model.get_image_features(**proc(images=images, return_tensors="pt")))
            scores = (vec @ texts.T) * 100
            for i, row in enumerate(group):
                row[f"clip_brief_{stage}"] = float(scores[i, 0])
                row[f"clip_theme_{stage}"] = float(scores[i, i + 1])
            diversity[series][stage] = float((1 - vec @ vec.T).triu(diagonal=1).sum() / 15)
    return diversity


def make_sheet(paths, labels, cols, dest):
    tile = 192
    rows = (len(paths) + cols - 1) // cols
    out = Image.new("RGB", (cols * (tile + 12) + 12, rows * 224 + 12), "#f2f4f6")
    labels_draw = ImageDraw.Draw(out)
    font = ImageFont.load_default(size=16)
    for i, (path, label) in enumerate(zip(paths, labels)):
        x, y = 12 + i % cols * (tile + 12), 12 + i // cols * 224
        labels_draw.text((x, y), label, fill="#131b2b", font=font)
        out.paste(read_rgb(path).resize((tile, tile), Image.Resampling.LANCZOS), (x, y + 23))
    out.save(dest)


def sheets(dest):
    for series in "AB":
        tags = [f"{series}{i}" for i in range(1, 7)]
        labels = [f"{tag} / {stage}" for stage in ("raw", "styled", "final") for tag in tags]
        make_sheet([dest / (label.replace(" / ", "_") + ".png") for label in labels],
                   labels, 6, dest / f"sheet_{series}.png")
    tags = [f"{series}{i}" for series in "AB" for i in range(1, 7)]
    random.SystemRandom().shuffle(tags)
    ids = list(map(str, range(1, 13)))
    make_sheet([dest / f"{tag}_final.png" for tag in tags], ids, 4, dest / "blind_sheet.png")
    save_json(dest / "blind_key.json", dict(zip(ids, tags)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("gen", "style", "eval", "all"))
    parser.add_argument("--out", type=lambda p: ROOT / p, default=ROOT / "results")
    parser.add_argument("--vgg-weights", type=lambda p: ROOT / p, default=ROOT / "../LR14/.cache/vgg19-dcbb9e9d.pth")
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    dest = args.out
    torch.set_num_threads(THREADS)
    torch.use_deterministic_algorithms(True)
    texts = prompts()
    if args.stage in ("gen", "all"):
        dest.mkdir(parents=True, exist_ok=True)
        gen_path = dest / "generation.json"
        started = now()
        spec_hash = file_hash(ROOT / "spec.md")
        pipe = load_generator(args.offline)
        entries = []
        for series in "AB":
            for i, (prompt, seed) in enumerate(zip(texts[series], SEEDS), 1):
                tag = f"{series}{i}"
                start = perf_counter()
                image = generate(pipe, prompt, seed)
                seconds = perf_counter() - start
                image.save(dest / f"{tag}_raw.png")
                entries.append(dict(image=tag, theme=THEMES[i-1], seed=seed, prompt=prompt,
                                    generation_s=seconds, raw_sha256=pixel_hash(image)))
                print(tag, "generation", round(seconds, 2), flush=True)
        repeat = generate(pipe, texts["A"][0], SEEDS[0])
        repeat.save(dest / "A1_repeat_raw.png")
        del pipe
        save_json(gen_path, dict(started_at=started, spec_sha256=spec_hash, entries=entries,
                                repeat_raw_sha256=pixel_hash(repeat), generation_finished_at=now()))

    generation = json.loads((dest / "generation.json").read_text(encoding="utf-8"))
    entries = generation["entries"]
    if args.stage in ("style", "all"):
        net = load_vgg(args.vgg_weights, args.offline)
        reference = style.load(STYLE_PATH)
        for row in entries:
            tag = row["image"]
            row.update(stylize(net, reference, read_rgb(dest / f"{tag}_raw.png"), dest, tag))
            print(tag, "style", round(row["style_s"], 2), flush=True)
        repeat = stylize(net, reference, read_rgb(dest / "A1_repeat_raw.png"), dest, "A1_repeat")
        repeat["raw_sha256"] = generation["repeat_raw_sha256"]
        evaluate_style(net, reference, entries, dest)
        del net
        comparisons = {
            step: dict(saved=entries[0][f"{step}_sha256"], repeat=repeat[f"{step}_sha256"],
                       equal=entries[0][f"{step}_sha256"] == repeat[f"{step}_sha256"])
            for step in ("raw", "styled", "final")
        }
        save_json(dest / "style.json", dict(entries=entries, repeat_A1=comparisons, style_finished_at=now()))
        sheets(dest)

    if args.stage in ("eval", "all"):
        styled = json.loads((dest / "style.json").read_text(encoding="utf-8"))
        entries = styled["entries"]
        diversity = evaluate_clip(entries, dest, args.offline)
        columns = ["image", "theme", "seed", "generation_s", "style_s", "style_and_post_s", "content_dist",
                   "style_dist", "edge_final", *[f"clip_{label}_{stage}"
                   for label in ("brief", "theme") for stage in ("raw", "styled", "final")]]
        with (dest / "metrics.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=columns, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(entries)
        metrics = {s: {k: mean(row[k] for row in entries if row["image"][0] == s)
                       for k in columns[3:]} for s in "AB"}
        save_json(dest / "passport.json", dict(
            variant=1, marking=MARKING, started_at=generation["started_at"], finished_at=now(),
            spec_sha256=generation["spec_sha256"], prompt_sources={
                "A": "Codex, assistant_answer.json, журнал № 1",
                "B": "базовый шаблон методички: тема + бриф целиком",
            }, brief=BRIEF, style_reference=dict(file=STYLE_PATH.name, sha256=file_hash(STYLE_PATH),
                rights="Общественное достояние",
                source="https://commons.wikimedia.org/wiki/File:Tsunami_by_hokusai_19th_century.jpg"),
            generation=dict(model=MODEL, revision=REVISION, weight_variant="fp16",
                            dtype="float32", size=512, steps=1, guidance=0, attention_slicing=True,
                            license="Stability AI Community License"),
            stylization=dict(size=style.SIZE, max_iterations=style.STEPS, ratio=RATIO, style_scale=style.SCALE,
                            content_layer=style.CONTENT_LAYER, style_layers=list(style.STYLE),
                            vgg_weights=VGG19_Weights.IMAGENET1K_V1.url, vgg_sha256=VGG_HASH,
                            initialization="content", color="full", optimizer="L-BFGS strong_wolfe",
                            lr=1.0, history_size=50, style_crop="LANCZOS, short side 192, center crop",
                            mean=style.MEAN.flatten().tolist(), std=style.STD.flatten().tolist()),
            postprocessing=dict(operation="unsharp mask after stylization", amount=1.0, sigma=1.0,
                                padding="reflect", kernel=7, input="float tensor before PNG quantization"),
            clip=dict(id=CLIP, revision=CLIP_REV, similarity="100 × cosine"),
            environment=dict(python=platform.python_version(), platform=platform.platform(),
                cpu=platform.processor(), device="CPU", threads=THREADS, deterministic=True,
                packages={name: version(name) for name in
                          ("torch", "torchvision", "transformers", "diffusers", "numpy", "Pillow")}),
            entries=entries, series_means=metrics, series_diversity=diversity,
            repeat_A1=styled["repeat_A1"], expert=dict(status="waiting_for_two_human_forms", kappa=None),
            release=dict(status="pending", reason="Требуются две независимые экспертные оценки"),
        ))
        print("Evaluation complete", flush=True)


if __name__ == "__main__":
    main()
