"""Пересчитать три метрики из сохранённых весов и сверить со снимками."""
import json
import math
import sys

from experiment import OUT, PLAN, CONFIGS, gan, save_json, torch
import lab07_lib as scenes


def verify():
    checks = []
    for seed in PLAN["seeds"]:
        for mode, cfg in CONFIGS.items():
            path = OUT / f"{mode}_{seed}"
            run = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
            model = gan.Gen(cfg["z"], cfg["gw"], cfg["bn"])
            model.load_state_dict(torch.load(path.with_suffix(".pt"), weights_only=True))
            measured = gan.metrics(model, PLAN["dataset"], seed)
            for key, value in measured.items():
                assert math.isclose(value, run["metrics"][key], abs_tol=1e-6)
                if seed == 101:
                    assert math.isclose(value, run["snapshots"]["1000"][key], abs_tol=1e-6)
            checks.append(dict(mode=mode, seed=seed, **measured))
    result = dict(status="PASS", weights=checks)
    if "--repeat" in sys.argv:
        repeated = []
        xtr = scenes.dataset(PLAN["dataset"])[0]
        for mode, cfg in CONFIGS.items():
            print(f"REPEAT {mode}_101", flush=True)
            model, hist = gan.train_gan(xtr[:cfg["n_train"]], cfg, 101)
            measured = gan.metrics(model, PLAN["dataset"], 101)
            original = json.loads((OUT / f"{mode}_101.json").read_text(encoding="utf-8"))
            for key, value in measured.items():
                assert math.isclose(value, original["metrics"][key], abs_tol=1e-6)
            for key, values in hist.items():
                assert all(math.isclose(a, b, abs_tol=1e-6)
                           for a, b in zip(values, original["history"][key], strict=True))
            repeated.append(dict(mode=mode, seed=101, **measured))
        result["independent_repeat_seed_101"] = repeated
    save_json(OUT / "verification.json", result)
    print("PASS")


if __name__ == "__main__":
    verify()
