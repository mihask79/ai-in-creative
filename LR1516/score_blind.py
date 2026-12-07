"""Compute Cohen's kappa before revealing the blind-sheet key."""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean

from protocol import ROOT, WEIGHTS, save_json


def read_form(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    scores = {int(row["id"]): tuple(int(row[k]) for k in ("K1", "K2", "K3")) for row in rows}
    if len(rows) != 12 or set(scores) != set(range(1, 13)):
        raise ValueError(f"{path}: expected one row per image, IDs 1–12")
    if any(not 1 <= score <= 5 for values in scores.values() for score in values):
        raise ValueError(f"{path}: all scores must be integers from 1 to 5")
    return scores


def weighted(scores):
    return round(sum(w * s for w, s in zip(WEIGHTS, scores)), 8)


def agreement(a, b):
    observed = mean(left == right for left, right in zip(a, b))
    p_a, p_b = mean(a), mean(b)
    expected = p_a * p_b + (1 - p_a) * (1 - p_b)
    kappa = (observed - expected) / (1 - expected) if expected < 1 else None
    return observed, expected, kappa


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--results", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    if args.first.resolve() == args.second.resolve():
        parser.error("Pass two independently completed forms")
    first, second = map(read_form, (args.first, args.second))
    ids = list(range(1, 13))
    a = [weighted(first[i]) >= 4 for i in ids]
    b = [weighted(second[i]) >= 4 for i in ids]
    observed, expected, kappa = agreement(a, b)
    expert = dict(status="scored", observed_agreement=observed, expected_agreement=expected, kappa=kappa,
                  scores=[dict(id=i, first=first[i], second=second[i],
                               first_accept=a[i - 1], second_accept=b[i - 1]) for i in ids])
    passport_path = args.results / "passport.json"
    passport = json.loads(passport_path.read_text(encoding="utf-8"))
    if kappa is None or kappa < 0.4:
        expert["status"] = "repeat_before_unblinding"
        passport["expert"] = expert
        passport["release"] = dict(status="pending", reason="Требуется повтор слепой оценки")
        save_json(args.results / "expert_scores.json", expert)
        save_json(passport_path, passport)
        print(f"κ = {kappa}. Уточните критерии и повторите оценку до раскрытия ключа.")
        return
    key = json.loads((args.results / "blind_key.json").read_text(encoding="utf-8"))
    qualified = []
    summary = {}
    reproduced = passport["repeat_A1"]["final"]["equal"]
    for series in "AB":
        group = [i for i in ids if key[str(i)].startswith(series)]
        accepted = [i for i in group if a[i - 1] and b[i - 1] and
                    min(first[i][0], first[i][2], second[i][0], second[i][2]) >= 4]
        score = round(mean(weighted(form[i]) for form in (first, second) for i in group), 8)
        summary[series] = dict(accepted=[key[str(i)] for i in accepted], mean=score)
        if len(accepted) >= 5 and reproduced:
            qualified.append(series)
    best = max((summary[s]["mean"] for s in qualified), default=None)
    release = [s for s in qualified if summary[s]["mean"] == best]
    passport["expert"] = {**expert, "series": summary}
    passport["release"] = dict(status="release" if release else "revise", series=release)
    save_json(args.results / "expert_scores.json", passport["expert"])
    save_json(passport_path, passport)
    print(f"κ = {kappa:.4f}, выпуск: {', '.join(release) or 'доработать'}")


if __name__ == "__main__":
    main()
