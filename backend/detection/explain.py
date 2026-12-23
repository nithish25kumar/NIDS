"""
explain.py
==========
Answers "why did this alert fire?" for a random forest prediction.

Every split a flow passes through changes the forest's probability for the
predicted class. Crediting each change to the feature used in that split gives
contributions that add up exactly to

    predicted probability - average probability in the training data

(the "decision path" method of Saabas). It needs no extra library.
"""

import numpy as np

READABLE = {
    "Flow Duration": ("Connection length", "us"),
    "Total Fwd Packets": ("Packets sent by source", ""),
    "Total Backward Packets": ("Packets sent back", ""),
    "Total Length of Fwd Packets": ("Data sent by source", "bytes"),
    "Total Length of Bwd Packets": ("Data sent back", "bytes"),
    "Flow Bytes/s": ("Data rate", "bytes/s"),
    "Flow Packets/s": ("Packet rate", "packets/s"),
    "Fwd IAT Total": ("Time between first and last packet from source", "us"),
    "Bwd IAT Total": ("Time between first and last reply packet", "us"),
    "Fwd Header Length": ("Header bytes from source", "bytes"),
    "Bwd Header Length": ("Header bytes in replies", "bytes"),
    "Fwd Packets/s": ("Packet rate from source", "packets/s"),
    "Bwd Packets/s": ("Reply packet rate", "packets/s"),
    "Min Packet Length": ("Smallest packet", "bytes"),
    "Max Packet Length": ("Largest packet", "bytes"),
    "Packet Length Mean": ("Average packet length", "bytes"),
    "Packet Length Std": ("Variation in packet length", "bytes"),
    "Down/Up Ratio": ("Reply packets per packet sent", ""),
    "Average Packet Size": ("Average packet size", "bytes"),
    "act_data_pkt_fwd": ("Packets with data from source", ""),
    "min_seg_size_forward": ("Smallest header from source", "bytes"),
}
_STATISTIC = {"Max": "Largest", "Min": "Smallest", "Mean": "Average", "Std": "Variation in"}
_QUANTITY = {
    "Fwd Packet Length": ("packet from source", "bytes"),
    "Bwd Packet Length": ("reply packet", "bytes"),
    "Flow IAT": ("gap between packets", "us"),
    "Fwd IAT": ("gap between packets from source", "us"),
    "Bwd IAT": ("gap between reply packets", "us"),
    "Active": ("active period", "us"),
    "Idle": ("idle period", "us"),
}
for _prefix, (_noun, _unit) in _QUANTITY.items():
    for _stat, _word in _STATISTIC.items():
        READABLE.setdefault(f"{_prefix} {_stat}", (f"{_word} {_noun}", _unit))


def contributions(forest, x: np.ndarray, class_index: int) -> tuple[float, np.ndarray]:
    """Returns (average probability, contribution of each feature) for one flow."""
    x = np.asarray(x, dtype=np.float32)
    credit = np.zeros(len(x))
    base = 0.0
    for estimator in forest.estimators_:
        tree = estimator.tree_
        path = tree.decision_path(x.reshape(1, -1)).indices  # node ids, root first
        values = tree.value[path, 0, :]
        probability = values[:, class_index] / values.sum(axis=1)
        base += probability[0]
        np.add.at(credit, tree.feature[path[:-1]], np.diff(probability))
    trees = len(forest.estimators_)
    return base / trees, credit / trees


def explain(forest, features: list[str], x: np.ndarray, class_index: int,
            benign_medians: list[float], top: int = 5) -> list[dict]:
    """The features that pushed the forest hardest towards the predicted class."""
    _, credit = contributions(forest, x, class_index)
    reasons = []
    for i in np.argsort(credit)[::-1][:top]:
        if credit[i] <= 0:
            break
        label, unit = READABLE[features[i]]
        reasons.append({
            "feature": features[i],
            "label": label,
            "unit": unit,
            "value": round(float(x[i]), 3),
            "typical_benign": round(float(benign_medians[i]), 3),
            "contribution": round(float(credit[i]), 4),
        })
    return reasons
