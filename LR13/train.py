import time
from pathlib import Path

import numpy as np
import lab07_lib as scenes
import lab11_lib as gan

OUT = Path(__file__).resolve().parent / "artifacts"
STEPS = (300, 700, 1500, 3000)
CONFIG = dict(gan.BASE, steps=3000)
POOL = 2048


def main():
    OUT.mkdir(exist_ok=True)
    path = OUT / "gen13_disc.npz"
    history_path = OUT / "training_history.npz"
    if path.exists() and history_path.exists():
        return
    train = scenes.dataset("disc")[0]
    pools = {}

    def snapshot(step, model):
        count = POOL if step >= 1500 else 1024
        pools[f"base_{step}"] = (gan.sample(model, count, 500 + step) * 255).round().byte().numpy()
        print(f"snapshot {step}: {count} images", flush=True)

    started = time.perf_counter()
    _, history = gan.train_gan(train, CONFIG, 101, snapshots=STEPS, on_snapshot=snapshot)
    for destination, values in ((history_path, history), (path, pools)):
        temporary = destination.with_suffix(".tmp")
        with temporary.open("wb") as file:
            np.savez_compressed(file, **values)
        temporary.replace(destination)
    print(f"Training and samples: {time.perf_counter() - started:.2f} s", flush=True)


if __name__ == "__main__":
    main()
