"""Verify the recorded outputs and package the submission and blind review."""
import csv
import hashlib
import json
import math
import zipfile
from pathlib import Path
from statistics import mean

from PIL import Image

from protocol import ROOT, SEEDS, file_hash, prompts

OUT = ROOT / "results"


def image_hash(path, size):
    with Image.open(path) as image:
        assert image.mode == "RGB" and image.size == (size, size), path
        return hashlib.sha256(image.tobytes()).hexdigest()


def verify():
    passport = json.loads((OUT / "passport.json").read_text(encoding="utf-8"))
    assert passport["spec_sha256"] == file_hash(ROOT / "spec.md")
    assert passport["style_reference"]["sha256"] == file_hash(ROOT / "data/style_hokusai.jpg")
    entries = passport["entries"]
    texts = prompts()
    tags = [f"{s}{i}" for s in "AB" for i in range(1, 7)]
    assert [row["image"] for row in entries] == tags
    for row in entries:
        tag = row["image"]
        i = int(tag[1:]) - 1
        assert row["seed"] == SEEDS[i] and row["prompt"] == texts[tag[0]][i]
        for stage, size in (("raw", 512), ("styled", 192), ("final", 192)):
            assert row[f"{stage}_sha256"] == image_hash(OUT / f"{tag}_{stage}.png", size)
    repeat = passport["repeat_A1"]
    for stage, size in (("raw", 512), ("styled", 192), ("final", 192)):
        row = repeat[stage]
        assert row["saved"] == entries[0][f"{stage}_sha256"]
        assert row["repeat"] == image_hash(OUT / f"A1_repeat_{stage}.png", size)
        assert row["equal"] == (row["saved"] == row["repeat"])
    with (OUT / "metrics.csv").open(newline="", encoding="utf-8") as stream:
        metrics = list(csv.DictReader(stream))
    assert [row["image"] for row in metrics] == tags
    for series, summary in passport["series_means"].items():
        group = [r for r in metrics if r["image"][0] == series]
        for key, value in summary.items():
            assert math.isclose(value, mean(float(row[key]) for row in group))
    key = json.loads((OUT / "blind_key.json").read_text(encoding="utf-8"))
    assert set(key) == set(map(str, range(1, 13))) and sorted(key.values()) == tags
    with Image.open(OUT / "blind_sheet.png") as blind:
        for pos, tag in key.items():
            row, col = divmod(int(pos) - 1, 4)
            x, y = 12 + col * 204, 35 + row * 224
            area = blind.crop((x, y, x + 192, y + 192))
            assert hashlib.sha256(area.tobytes()).hexdigest() == image_hash(OUT / f"{tag}_final.png", 192)
    return repeat["final"]["equal"]


def package():
    matched = verify()
    blind_sources = {
        "blind_sheet.png": OUT / "blind_sheet.png",
        "blank_scores.csv": ROOT / "blank_scores.csv",
        "instructions.md": ROOT / "blind_instructions.md",
        "style_hokusai.jpg": ROOT / "data/style_hokusai.jpg",
    }
    blind_zip = ROOT / "LR1516_blind_review.zip"
    with zipfile.ZipFile(blind_zip, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, path in blind_sources.items():
            archive.write(path, name)
    files = sorted(path for path in ROOT.iterdir() if path.is_file() and path.suffix != ".zip"
                   and path.name != "SHA256SUMS.txt")
    for folder in ("data", "results", "reports"):
        files.extend(sorted(path for path in (ROOT / folder).iterdir() if path.is_file()))
    files.append(blind_zip)
    manifest = ROOT / "SHA256SUMS.txt"
    manifest.write_text("".join(f"{file_hash(path)}  {path.relative_to(ROOT).as_posix()}\n"
                                for path in files), encoding="utf-8")
    files.append(manifest)
    package_path = ROOT / "LR1516_variant_1.zip"
    with zipfile.ZipFile(package_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, Path("LR1516") / path.relative_to(ROOT))
    for path in (blind_zip, package_path):
        with zipfile.ZipFile(path) as archive:
            assert archive.testzip() is None
    print(f"PASS: 39 stage images, metrics, blind key, archives. Repeat A1 matched: {matched}.")


if __name__ == "__main__":
    package()
