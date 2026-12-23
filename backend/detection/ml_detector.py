"""
ml_detector.py
===============
Loads the model written by ml_training/train_model.py and classifies flows
described by the features in capture/flow_features.py.
"""

import os

import joblib
import numpy as np

import config
from capture.flow_features import FEATURES
from detection.explain import explain

BENIGN = "BENIGN"


class MLDetector:
    def __init__(self, model_path: str = None):
        model_path = model_path or config.MODEL_PATH
        self.ready = os.path.exists(model_path)
        if not self.ready:
            return
        bundle = joblib.load(model_path)
        if bundle["features"] != FEATURES:
            raise ValueError("The model was trained on different features. Run ml_training/train_model.py.")
        self.model = bundle["model"]
        self.classes = self.model.classes_
        self.benign_medians = bundle["benign_medians"]
        self._thresholds = np.array([bundle["thresholds"][c] for c in self.classes])
        self._benign = list(self.classes).index(BENIGN)

    def classify(self, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """
        Class index and confidence for each row (columns = FEATURES). An attack
        less certain than its threshold is reported as benign.
        """
        proba = self.model.predict_proba(np.asarray(X, dtype=np.float32))
        best = proba.argmax(axis=1)
        unsure = proba[np.arange(len(proba)), best] < self._thresholds[best]
        best[unsure] = self._benign
        return best, proba[np.arange(len(proba)), best]

    def predict_batch(self, flows: list[dict]) -> list[dict]:
        """One {"label", "confidence", "is_attack", "reasons"} per flow."""
        if not self.ready or not flows:
            return []
        X = np.array([[flow[name] for name in FEATURES] for flow in flows], dtype=np.float32)
        results = []
        for x, index, confidence in zip(X, *self.classify(X), strict=True):
            is_attack = bool(index != self._benign)
            results.append({
                "label": str(self.classes[index]),
                "confidence": float(confidence),
                "is_attack": is_attack,
                "reasons": explain(self.model, FEATURES, x, index, self.benign_medians)
                if is_attack else [],
            })
        return results
