"""
evaluate.py
===========
Measures backend/models/shieldx_model.joblib through the backend's own
MLDetector, so the reported numbers are those of the code that raises alerts.

    python evaluate.py 2017     flows held out from CICIDS2017
    python evaluate.py 2018     CSE-CIC-IDS2018, a network the model never saw

Reports are written to ml_training/reports/.
"""

import json
import os
import sys
from collections import Counter

import numpy as np

from dataset import BENIGN, HERE, iter_2018, load_2017
from detection.ml_detector import MLDetector

REPORTS = os.path.join(HERE, "reports")


def summarize(pairs: Counter) -> dict:
    """pairs counts (true label, predicted label)."""
    labels = sorted({true for true, _ in pairs} | {pred for _, pred in pairs})
    total = sum(pairs.values())
    benign = sum(n for (t, _), n in pairs.items() if t == BENIGN)
    false_alarms = sum(n for (t, p), n in pairs.items() if t == BENIGN and p != BENIGN)
    caught = sum(n for (t, p), n in pairs.items() if t != BENIGN and p != BENIGN)
    classes = {}
    for label in labels:
        right = pairs[label, label]
        actual = sum(n for (t, _), n in pairs.items() if t == label)
        predicted = sum(n for (_, p), n in pairs.items() if p == label)
        flagged = sum(n for (t, p), n in pairs.items() if t == label and p != BENIGN)
        classes[label] = {
            "flows": actual,
            "precision": right / predicted if predicted else None,
            "recall": right / actual if actual else None,
            "f1": 2 * right / (actual + predicted),
            "flagged_as_any_attack": flagged / actual if actual else None,
        }
    return {
        "flows": total,
        "accuracy": sum(pairs[c, c] for c in labels) / total,
        "always_benign_accuracy": benign / total,
        "macro_f1": float(np.mean([c["f1"] for c in classes.values() if c["flows"]])),
        "attacks_caught": caught / (total - benign),
        "false_alarm_rate": false_alarms / benign,
        "alert_precision": caught / (caught + false_alarms) if caught + false_alarms else None,
        "classes": classes,
    }


def as_text(title: str, s: dict) -> str:
    def cell(v):
        return "     -" if v is None else f"{v:6.3f}"

    lines = [title, "=" * len(title),
             f"Flows tested                    {s['flows']:,}",
             f"Accuracy                        {s['accuracy']:.2%}",
             f"  always answering BENIGN       {s['always_benign_accuracy']:.2%}",
             f"Macro F1 (classes count equally) {s['macro_f1']:.3f}",
             f"Attack flows caught             {s['attacks_caught']:.2%}",
             f"Benign flows wrongly flagged    {s['false_alarm_rate']:.3%}",
             f"Alerts that are real attacks    {s['alert_precision']:.2%}", "",
             f"{'class':18s}{'flows':>10s} precision recall     f1  flagged as any attack"]
    for name, c in s["classes"].items():
        lines.append(f"{name:18s}{c['flows']:10,d}    {cell(c['precision'])} {cell(c['recall'])} "
                     f"{cell(c['f1'])}  {cell(c['flagged_as_any_attack'])}")
    return "\n".join(lines) + "\n"


def count_pairs(detector: MLDetector, X, y) -> Counter:
    predicted = detector.classes[detector.classify(X)[0]]
    return Counter(zip(y.tolist(), predicted.tolist()))


def evaluate_2017(detector) -> dict:
    X, y, is_test = load_2017()
    hashes = np.array([hash(row.tobytes()) for row in X])
    unseen = ~np.isin(hashes[is_test], hashes[~is_test])
    X, y = X[is_test], y[is_test]
    return {
        "CICIDS2017, held-out 20%": count_pairs(detector, X, y),
        "CICIDS2017, held-out flows with no exact copy in training":
            count_pairs(detector, X[unseen], y[unseen]),
    }


def evaluate_2018(detector) -> dict:
    pairs = Counter()
    for name, X, y in iter_2018():
        pairs += count_pairs(detector, X, y)
        print(f"  {name}: {len(y):,} flows", flush=True)
    return {"CSE-CIC-IDS2018, never used in training": pairs}


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else ""
    if which not in ("2017", "2018"):
        sys.exit(__doc__)
    detector = MLDetector()
    detector.model.n_jobs = -1
    results = (evaluate_2017 if which == "2017" else evaluate_2018)(detector)

    summaries = {title: summarize(pairs) for title, pairs in results.items()}
    text = "\n".join(as_text(title, s) for title, s in summaries.items())
    print("\n" + text)
    os.makedirs(REPORTS, exist_ok=True)
    with open(os.path.join(REPORTS, f"cicids{which}.txt"), "w") as f:
        f.write(text)
    for title, pairs in results.items():
        summaries[title]["confusion"] = [[t, p, n] for (t, p), n in sorted(pairs.items())]
    with open(os.path.join(REPORTS, f"cicids{which}.json"), "w") as f:
        json.dump(summaries, f, indent=1)


if __name__ == "__main__":
    main()
