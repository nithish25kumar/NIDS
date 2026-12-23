"""
train_model.py
==============
Trains the ShieldX flow classifier on CICIDS2017, using only features that live
capture can compute.

    1. Put the eight CICIDS2017 "MachineLearningCSV" files in ml_training/data/
    2. pip install -r requirements.txt
    3. python train_model.py          (about 5 minutes on 4 cores)

The flows are split three ways: training, validation (used to choose alert
thresholds) and test (used only by evaluate.py).

Output: backend/models/shieldx_model.joblib, which the backend loads directly.
"""

import os

import joblib
import numpy as np
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import precision_recall_curve
from sklearn.model_selection import train_test_split

from dataset import BENIGN, FEATURES, HERE, RANDOM_STATE, load_2017

MODEL_PATH = os.path.join(HERE, "..", "backend", "models", "shieldx_model.joblib")
TREES = 60
# Too few validation flows to choose a threshold from
MIN_VALIDATION_FLOWS = 50


def choose_thresholds(proba: np.ndarray, y: np.ndarray, classes: np.ndarray) -> dict:
    """
    For each attack, the confidence below which the flow is treated as benign.
    Chosen on validation flows for the best F1. This is what stops rare classes
    such as Bot from producing mostly false alarms.
    """
    top = proba.argmax(axis=1)
    thresholds = {}
    for i, name in enumerate(classes):
        thresholds[name] = 0.0
        candidates = top == i
        is_class = y == name
        if name == BENIGN or is_class.sum() < MIN_VALIDATION_FLOWS or not candidates.any():
            continue
        precision, recall, cuts = precision_recall_curve(is_class[candidates],
                                                         proba[candidates, i])
        recall = recall * is_class[candidates].sum() / is_class.sum()
        f1 = 2 * precision * recall / np.maximum(precision + recall, 1e-12)
        thresholds[name] = float(cuts[f1[:-1].argmax()])
    return thresholds


def main():
    print("Loading CICIDS2017 ...")
    X, y, is_test = load_2017()
    X, y = X[~is_test], y[~is_test]
    X_train, X_val, y_train, y_val = train_test_split(
        X, y, test_size=0.15, random_state=RANDOM_STATE, stratify=y)

    print(f"Training on {len(X_train):,} flows ...", flush=True)
    model = RandomForestClassifier(
        n_estimators=TREES, max_depth=25, min_samples_split=4,
        n_jobs=-1, random_state=RANDOM_STATE)
    model.fit(X_train, y_train)

    thresholds = choose_thresholds(model.predict_proba(X_val), y_val, model.classes_)
    for name, cut in thresholds.items():
        print(f"  {name:20s} alert at {cut:.2f} or above" if cut else f"  {name:20s} top class wins")

    model.n_jobs = 1  # threads slow down the small batches seen at run time
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump({
        "model": model,
        "features": FEATURES,
        "thresholds": thresholds,
        "benign_medians": np.median(X_train[y_train == BENIGN], axis=0).tolist(),
        "sklearn_version": sklearn.__version__,
    }, MODEL_PATH, compress=("xz", 6))
    print(f"Saved {os.path.normpath(MODEL_PATH)} ({os.path.getsize(MODEL_PATH) / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
