"""
engine.py
=========
Ties together SignatureEngine (per-packet rules) and MLDetector (per-flow
classification) into one place, persists alerts to the DB, and notifies
any registered callback (main.py wires this to the WebSocket broadcaster).
"""

import datetime
import json
import threading

import config
from db.database import Alert, SessionLocal
from detection.ml_detector import MLDetector
from detection.signatures import SignatureEngine

SEVERITY_BY_ATTACK_TYPE = {
    "DDoS": "critical",
    "DoS Hulk": "critical",
    "DoS GoldenEye": "critical",
    "DoS slowloris": "critical",
    "DoS Slowhttptest": "critical",
    "PortScan": "warning",
    "Bot": "critical",
    "Infiltration": "critical",
    "Heartbleed": "critical",
    "Web Attack": "warning",
    "FTP-Patator": "warning",
    "SSH-Patator": "warning",
}


class DetectionEngine:
    def __init__(self, on_alert=None):
        self.signatures = SignatureEngine()
        self.ml = MLDetector()
        self.on_alert = on_alert  # callable(alert_dict) -> None, e.g. websocket broadcast
        self._lock = threading.Lock()
        self._recent = {}  # (source, target, attack) -> [time of last alert, repeats since]

    # ---------- Per-packet path (live capture) ----------
    def process_packet(self, pkt_meta: dict):
        for alert in self.signatures.inspect(pkt_meta):
            self._raise(alert, pkt_meta["timestamp"])

    # ---------- Per-flow path (ML, from aggregator or CSV replay) ----------
    def process_flows(self, flows: list[dict], now: float = None) -> list[dict]:
        """
        Classifies flows (feature dicts with a "_meta" entry) and raises alerts.
        Returns every prediction. Without `now`, repeated alerts are all kept.
        """
        if not self.ml.ready:
            return []  # no trained model yet: only the signature rules run
        predictions = self.ml.predict_batch(flows)
        for flow, prediction in zip(flows, predictions, strict=True):
            if not prediction["is_attack"]:
                continue
            meta, label = flow["_meta"], prediction["label"]
            alert = {
                "detection_type": "anomaly",
                "rule_or_label": label,
                "severity": SEVERITY_BY_ATTACK_TYPE.get(label, "warning"),
                "confidence": prediction["confidence"],
                "source_ip": meta.get("src_ip"),
                "destination_ip": meta.get("dst_ip"),
                "source_port": meta.get("src_port"),
                "destination_port": meta.get("dst_port"),
                "protocol": meta.get("protocol"),
                "description": f"ML model classified flow as {label} "
                               f"({prediction['confidence']:.1%} confidence)",
                "reasons": prediction["reasons"],
            }
            if now is None:
                self._emit(alert)
            else:
                self._raise(alert, now)
        return predictions

    # ---------- persistence + broadcast ----------
    def _raise(self, alert: dict, now: float):
        """Emit the alert unless the same one was emitted moments ago."""
        key = (alert["source_ip"], alert["destination_ip"], alert["rule_or_label"])
        with self._lock:
            last = self._recent.get(key)
            if last and now - last[0] < config.ALERT_COOLDOWN_SECONDS:
                last[1] += 1
                return
            repeats = last[1] if last else 0
            self._recent[key] = [now, 0]
            if len(self._recent) > 10_000:
                self._recent = {k: v for k, v in self._recent.items()
                                if now - v[0] < config.ALERT_COOLDOWN_SECONDS}
        if repeats:
            alert["description"] += f". {repeats} similar detections since the previous alert"
        self._emit(alert)

    def _emit(self, alert: dict):
        db = SessionLocal()
        try:
            record = Alert(
                timestamp=datetime.datetime.now(datetime.UTC).replace(tzinfo=None),
                reasons=json.dumps(alert.get("reasons") or []),
                **{name: alert.get(name) for name in (
                    "source_ip", "destination_ip", "source_port", "destination_port",
                    "protocol", "detection_type", "rule_or_label", "severity",
                    "confidence", "description")},
            )
            db.add(record)
            db.commit()
            payload = record.to_dict()
        finally:
            db.close()

        if self.on_alert:
            self.on_alert(payload)
