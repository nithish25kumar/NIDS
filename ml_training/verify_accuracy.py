"""
verify_accuracy.py
==================
Independently re-checks the accuracy of the SAVED ShieldX model.

It rebuilds the exact same 80/20 test split that train_model.py used
(same data, same random_state=42, stratified), loads the saved model
(ml_training/artifacts/ids_model.pkl) and measures it on that test set.
It also prints the "always say BENIGN" baseline, so the accuracy figure can be
read honestly next to the more demanding macro-F1.

Put this file in the ml_training/ folder (next to train_model.py) and run:
    python3 verify_accuracy.py

Outputs (saved in ml_training/artifacts/):
    verification_report.txt
    confusion_matrix.png
"""

import os
import json
import joblib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import accuracy_score, f1_score, classification_report, confusion_matrix

from train_model import load_all_csvs, clean_dataframe, build_datasets, ARTIFACT_DIR


def main():
    df = clean_dataframe(load_all_csvs())
    X_train, X_test, y_train, y_test, scaler, le, cols = build_datasets(df)

    model = joblib.load(os.path.join(ARTIFACT_DIR, "ids_model.pkl"))
    saved_scaler = joblib.load(os.path.join(ARTIFACT_DIR, "scaler.pkl"))
    saved_cols = json.load(open(os.path.join(ARTIFACT_DIR, "feature_columns.json")))

    same_features = saved_cols == cols
    same_split = bool(np.allclose(saved_scaler.mean_, scaler.mean_))

    pred = model.predict(X_test)
    acc = accuracy_score(y_test, pred)
    f1_macro = f1_score(y_test, pred, average="macro")
    f1_weighted = f1_score(y_test, pred, average="weighted")

    benign_idx = int(np.where(le.classes_ == "BENIGN")[0][0])
    baseline = float(np.mean(y_test == benign_idx))     # accuracy of "always BENIGN"
    attack_mask = y_test != benign_idx
    attack_recall = float(np.mean(pred[attack_mask] != benign_idx))
    false_alarm = float(np.mean(pred[~attack_mask] != benign_idx))

    lines = [
        "SHIELDX - INDEPENDENT ACCURACY CHECK",
        "=" * 60,
        f"Test flows                       : {len(y_test):,}",
        f"Same feature list as training    : {same_features}",
        f"Same train/test split reproduced : {same_split}",
        "",
        f"Accuracy                         : {acc:.4f}  ({acc:.2%})",
        f"F1 macro (every class equal)     : {f1_macro:.4f}",
        f"F1 weighted                      : {f1_weighted:.4f}",
        "",
        f"Baseline: always answer BENIGN   : {baseline:.4f}  ({baseline:.2%})",
        f"Attack flows caught (any attack) : {attack_recall:.2%}",
        f"Normal flows wrongly flagged     : {false_alarm:.3%}",
        "",
        "Per-class report:",
        classification_report(y_test, pred, target_names=le.classes_, zero_division=0, digits=4),
    ]
    text = "\n".join(lines)
    print(text)
    with open(os.path.join(ARTIFACT_DIR, "verification_report.txt"), "w") as f:
        f.write(text)

    cm = confusion_matrix(y_test, pred)
    cmn = cm / cm.sum(axis=1, keepdims=True).clip(min=1)
    plt.figure(figsize=(12, 9.5))
    sns.heatmap(cmn, annot=True, fmt=".2f", cmap="Blues", vmin=0, vmax=1, annot_kws={"size": 7},
                xticklabels=le.classes_, yticklabels=le.classes_)
    plt.title("Confusion matrix (each row = share of that true class)")
    plt.xlabel("Predicted"); plt.ylabel("Actual")
    plt.xticks(rotation=45, ha="right"); plt.tight_layout()
    plt.savefig(os.path.join(ARTIFACT_DIR, "confusion_matrix.png"), dpi=170)
    print(f"\nSaved verification_report.txt and confusion_matrix.png to {ARTIFACT_DIR}")


if __name__ == "__main__":
    main()
