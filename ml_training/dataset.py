"""
dataset.py
==========
Loads CICIDS2017 (training and testing) and CSE-CIC-IDS2018 (never trained on)
into the feature set that live capture produces: backend/capture/flow_features.py.
"""

import glob
import os
import sys

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "backend"))

from capture.flow_features import FEATURES, canonicalize  # noqa: E402

DATA_2017 = os.path.join(HERE, "data")
DATA_2018 = os.path.join(HERE, "data_2018")
RANDOM_STATE = 42
BENIGN = "BENIGN"

# The three web attacks differ in what the HTTP request says, not in packet
# sizes or timing. Flow features cannot tell them apart, so they are one class.
WEB_ATTACK = "Web Attack"

LABELS_2018 = {
    "Benign": BENIGN,
    "Bot": "Bot",
    "FTP-BruteForce": "FTP-Patator",
    "SSH-Bruteforce": "SSH-Patator",
    "DoS attacks-GoldenEye": "DoS GoldenEye",
    "DoS attacks-Slowloris": "DoS slowloris",
    "DoS attacks-SlowHTTPTest": "DoS Slowhttptest",
    "DoS attacks-Hulk": "DoS Hulk",
    "DDoS attacks-LOIC-HTTP": "DDoS",
    "DDOS attack-LOIC-UDP": "DDoS",
    "DDOS attack-HOIC": "DDoS",
    "Brute Force -Web": WEB_ATTACK,
    "Brute Force -XSS": WEB_ATTACK,
    "SQL Injection": WEB_ATTACK,
    "Infilteration": "Infiltration",
}

# CICFlowMeter renamed its columns between the two datasets
COLUMNS_2018 = {
    "Tot Fwd Pkts": "Total Fwd Packets", "Tot Bwd Pkts": "Total Backward Packets",
    "TotLen Fwd Pkts": "Total Length of Fwd Packets",
    "TotLen Bwd Pkts": "Total Length of Bwd Packets",
    "Flow Byts/s": "Flow Bytes/s", "Flow Pkts/s": "Flow Packets/s",
    "Fwd IAT Tot": "Fwd IAT Total", "Bwd IAT Tot": "Bwd IAT Total",
    "Fwd Header Len": "Fwd Header Length", "Bwd Header Len": "Bwd Header Length",
    "Fwd Pkts/s": "Fwd Packets/s", "Bwd Pkts/s": "Bwd Packets/s",
    "Pkt Len Min": "Min Packet Length", "Pkt Len Max": "Max Packet Length",
    "Pkt Len Mean": "Packet Length Mean", "Pkt Len Std": "Packet Length Std",
    "Pkt Size Avg": "Average Packet Size", "Fwd Act Data Pkts": "act_data_pkt_fwd",
    "Fwd Seg Size Min": "min_seg_size_forward",
    **{f"{side} Pkt Len {stat}": f"{side} Packet Length {stat}"
       for side in ("Fwd", "Bwd") for stat in ("Max", "Min", "Mean", "Std")},
}


def normalize_label(label: str) -> str:
    label = str(label).strip()
    return WEB_ATTACK if label.startswith("Web Attack") else label


def usable_rows(X: np.ndarray) -> np.ndarray:
    """Rows without inf/NaN and with a positive duration."""
    return np.isfinite(X).all(axis=1) & (X[:, FEATURES.index("Flow Duration")] > 0)


def load_2017(data_dir: str = DATA_2017):
    """
    Returns (X, y, is_test). is_test marks the same stratified 20% that the
    project's first model was tested on, so results can be compared directly.
    """
    paths = sorted(glob.glob(os.path.join(data_dir, "*.csv")))
    if not paths:
        raise FileNotFoundError(f"No CICIDS2017 CSV files in {data_dir}")

    parts, original_labels = [], []
    for path in paths:
        df = pd.read_csv(path, low_memory=False, encoding="latin1")
        df.columns = df.columns.str.strip()
        df = df.replace([np.inf, -np.inf], np.nan).dropna()
        original_labels.append(df["Label"].str.strip().to_numpy())
        # The CSVs have no protocol column. TCP flows always carry a window.
        parts.append(canonicalize(df[FEATURES].to_numpy(float),
                                  df["Init_Win_bytes_forward"] == -1).astype(np.float32))
        print(f"  {os.path.basename(path)}: {len(df):,} flows", flush=True)

    X, original = np.concatenate(parts), np.concatenate(original_labels)
    codes = np.unique(original, return_inverse=True)[1]
    _, test = train_test_split(np.arange(len(X)), test_size=0.2,
                               random_state=RANDOM_STATE, stratify=codes)
    is_test = np.zeros(len(X), dtype=bool)
    is_test[test] = True
    y = np.array([normalize_label(name) for name in original])
    keep = usable_rows(X)
    return X[keep], y[keep], is_test[keep]


def iter_2018(data_dir: str = DATA_2018, chunk_rows: int = 500_000):
    """Yields (file name, X, y) chunks, labels mapped to the 2017 names."""
    wanted = {short: full for short, full in COLUMNS_2018.items() if full in FEATURES}
    wanted.update({name: name for name in FEATURES if name not in wanted.values()})
    paths = sorted(glob.glob(os.path.join(data_dir, "*.csv")))
    if not paths:
        raise FileNotFoundError(f"No CSE-CIC-IDS2018 CSV files in {data_dir}")
    for path in paths:
        for df in pd.read_csv(path, usecols=[*wanted, "Protocol", "Label"],
                              low_memory=False, chunksize=chunk_rows):
            df = df[df["Label"] != "Label"].rename(columns=wanted)  # repeated header rows
            numbers = df[[*FEATURES, "Protocol"]].apply(pd.to_numeric, errors="coerce")
            X = canonicalize(numbers[FEATURES].to_numpy(float), numbers["Protocol"] == 17)
            y = df["Label"].str.strip().map(LABELS_2018)
            if y.isna().any():
                raise ValueError(f"Unknown labels in {path}: {df['Label'][y.isna()].unique()}")
            keep = usable_rows(X)
            yield os.path.basename(path), X[keep].astype(np.float32), y.to_numpy()[keep]
