import csv
import hashlib
import json

import numpy as np

from calculate import OUT, SEEDS, SIZES, moments, select


def covariance_fid(real, fake):
    first, second = np.cov(real, rowvar=False), np.cov(fake, rowvar=False)
    vals, vecs = np.linalg.eigh(first)
    root = (vecs * np.sqrt(vals.clip(0))) @ vecs.T
    product = root @ second @ root
    trace_root = np.sqrt(np.linalg.eigvalsh((product + product.T) / 2).clip(0)).sum()
    return float(np.sum((real.mean(0) - fake.mean(0)) ** 2) +
                 np.trace(first) + np.trace(second) - 2 * trace_root)


def rows(name):
    with (OUT / name).open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


def main():
    result = json.loads((OUT / "results.json").read_text(encoding="utf-8"))
    by_seed = rows("metrics_by_seed.csv")
    curve = rows("fid_vs_n.csv")
    assert [(int(row["n"]), int(row["seed"])) for row in by_seed] == [
        (n, seed) for n in (500, 2000) for seed in SEEDS]
    assert [(int(row["n"]), int(row["seed"])) for row in curve] == [
        (n, seed) for n in SIZES for seed in SEEDS]
    stored = {(int(row["n"]), int(row["seed"])): float(row["fid"]) for row in curve}
    assert all(stored[int(r["n"]), int(r["seed"])] == float(r["fid"]) for r in by_seed)
    for metric, summary in result["metrics"].items():
        assert summary["A"] == moments([float(r[metric]) for r in by_seed[:5]])
        assert summary["B"] == moments([float(r[metric]) for r in by_seed[5:]])
    with np.load(OUT / "feat13_disc.npz") as features:
        real = features["real_train_bilinear"].astype(np.float64)
        fake = features["base_3000_bilinear"].astype(np.float64)
    comparisons = []
    for n in (500, 2000):
        repeated = covariance_fid(*select(real, fake, n, 101))
        recorded = stored[n, 101]
        np.testing.assert_allclose(repeated, recorded, atol=0.001, rtol=0)
        comparisons.append(dict(n=n, seed=101, repeated_fid=repeated, recorded_fid=recorded,
                                absolute_difference=abs(repeated - recorded)))
    check = {
        "status": "PASS",
        "method": "Independent covariance eigensolver",
        "comparisons": comparisons,
    }
    (OUT / "verification.json").write_text(json.dumps(check, indent=2), encoding="utf-8")
    files = sorted(path for path in OUT.iterdir()
                   if path.is_file() and path.suffix not in (".zip", ".tmp") and
                   path.name != "SHA256SUMS.txt" and not path.name.startswith("part13_"))
    (OUT / "SHA256SUMS.txt").write_text("".join(
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n" for path in files), encoding="utf-8")
    print(json.dumps(check, indent=2))


if __name__ == "__main__":
    main()
