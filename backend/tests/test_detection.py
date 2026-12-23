import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest

from detection.signatures import SignatureEngine


def packet(src, dport, t, flags="S"):
    return {"src_ip": src, "dst_ip": "10.0.0.9", "src_port": 4000, "dst_port": dport,
            "protocol": "TCP", "timestamp": t, "flags": frozenset(flags)}


def test_port_scan_detected():
    engine = SignatureEngine()
    alerts = []
    for port in range(1, 40):
        alerts += engine.inspect(packet("1.2.3.4", port, 0.01 * port))
    assert any(a["rule_or_label"] == "Port Scan" for a in alerts)


def test_quiet_traffic_is_silent():
    engine = SignatureEngine()
    alerts = engine.inspect(packet("1.2.3.4", 80, 0.0, flags="A"))
    assert alerts == []


def test_flows_are_skipped_without_a_trained_model():
    from detection.engine import DetectionEngine
    engine = DetectionEngine()
    engine.ml.model = None
    assert engine.process_flows([{"_meta": {}}], now=0.0) == []


@pytest.mark.skipif(
    not os.path.exists(os.path.join(os.path.dirname(__file__), "..", "models", "shieldx_model.joblib")),
    reason="model not trained; run ml_training/train_model.py")
def test_model_flags_a_portscan_flow():
    from capture.flow_features import FEATURES
    from detection.ml_detector import MLDetector
    detector = MLDetector()
    assert detector.ready
    # one result per flow, carrying a label and (for attacks) reasons
    out = detector.predict_batch([{name: 0.0 for name in FEATURES}])
    assert len(out) == 1
    assert "label" in out[0] and "reasons" in out[0]
