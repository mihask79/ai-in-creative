import argparse
import time

import numpy as np
import torch
from torch.nn.functional import interpolate
from pytorch_fid.inception import InceptionV3

from train import OUT, POOL, scenes


@torch.inference_mode()
def extract(images, net, name):
    path = OUT / f"part13_{name}.npy"
    if path.exists():
        return np.load(path)
    started = time.perf_counter()
    parts = []
    for batch in images.split(32):
        pixels = batch.float() / 255 if batch.dtype == torch.uint8 else batch
        resized = interpolate(pixels, (299, 299), mode="bilinear", align_corners=False)
        parts.append(net(resized.contiguous(memory_format=torch.channels_last))[0].flatten(1).numpy())
        if len(parts) % 16 == 0:
            print(f"{name}: {len(parts) * 32}/{len(images)}, {time.perf_counter()-started:.1f} s", flush=True)
    values = np.concatenate(parts)
    temporary = path.with_suffix(".tmp")
    with temporary.open("wb") as file:
        np.save(file, values)
    temporary.replace(path)
    print(f"{name}: {values.shape}, {time.perf_counter()-started:.1f} s", flush=True)
    return values


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--real-only", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    net = InceptionV3([3], resize_input=False).eval().to(memory_format=torch.channels_last)
    train, *_ = scenes.dataset("disc")
    features = {"real_train_bilinear": extract(train[:POOL], net, "real_train_bilinear")}
    if args.real_only:
        return
    with np.load(OUT / "gen13_disc.npz") as pools:
        for name in pools.files:
            label = f"{name}_bilinear"
            features[label] = extract(torch.from_numpy(pools[name]), net, label)
    path = OUT / "feat13_disc.npz"
    temporary = path.with_suffix(".tmp")
    with temporary.open("wb") as file:
        np.savez(file, **features)
    temporary.replace(path)


if __name__ == "__main__":
    main()
