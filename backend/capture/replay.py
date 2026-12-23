"""
replay.py
=========
Demo mode: replays rows of a CICIDS2017 CSV as if they were live flows. The rows
already hold flow features, so this skips packet capture and flow building.

Usage:
    python -m capture.replay --file ../ml_training/data/<a CICIDS2017 file>.csv --speed 20
"""

import argparse
import threading

import numpy as np
import pandas as pd

from capture.flow_features import FEATURES, canonicalize


def replay_csv(path: str, engine, speed: float = 10.0, limit: int = None,
               stop: threading.Event = None):
    """speed: rows per second. stop: set it to end the replay early."""
    stop = stop or threading.Event()
    df = pd.read_csv(path, low_memory=False, encoding="latin1", nrows=limit)
    df.columns = df.columns.str.strip()
    # Same rows as in training: no inf/NaN, positive duration
    df = df.replace([np.inf, -np.inf], np.nan).dropna(subset=FEATURES)
    df = df[df["Flow Duration"] > 0]
    is_udp = (df["Init_Win_bytes_forward"] == -1).to_numpy()
    X = canonicalize(df[FEATURES].to_numpy(float), is_udp)
    labels = df["Label"].str.strip().tolist() if "Label" in df else ["UNKNOWN"] * len(df)

    for i, row in enumerate(X):
        if stop.is_set():
            return
        source = df.iloc[i]
        flow = dict(zip(FEATURES, row.tolist(), strict=True))
        flow["_meta"] = {
            # The CSVs carry no addresses, so these are placeholders
            "src_ip": source.get("Source IP", "10.0.0.1"),
            "dst_ip": source.get("Destination IP", "10.0.0.2"),
            "src_port": None,
            "dst_port": int(source["Destination Port"]),
            "protocol": "UDP" if is_udp[i] else "TCP",
        }
        for result in engine.process_flows([flow]):
            print(f"[true={labels[i]}] -> predicted={result['label']} "
                  f"(confidence={result['confidence']:.2f})")
        if speed > 0:
            stop.wait(1.0 / speed)


if __name__ == "__main__":
    from db.database import init_db
    from detection.engine import DetectionEngine

    parser = argparse.ArgumentParser()
    parser.add_argument("--file", required=True, help="Path to a CICIDS2017 CSV")
    parser.add_argument("--speed", type=float, default=10.0, help="Rows per second")
    parser.add_argument("--limit", type=int, default=None, help="Max rows to replay")
    args = parser.parse_args()
    init_db()
    replay_csv(args.file, DetectionEngine(), speed=args.speed, limit=args.limit)
