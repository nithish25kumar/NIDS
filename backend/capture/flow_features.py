"""
flow_features.py
================
The one definition of the features ShieldX uses, shared by training
(ml_training/) and by live capture (flow_aggregator.py), so the model sees the
same quantities in both places.

The definitions follow CICFlowMeter, the tool that produced CICIDS2017. They
were checked against the dataset itself, including its less obvious habits:

* the first packet is counted twice in the "Packet Length" mean and std;
* standard deviations are sample deviations (n - 1);
* Down/Up Ratio is an integer division;
* Active/Idle statistics stay 0 until a flow has paused for over 5 seconds.

Columns of the dataset that are deliberately not used:

* Destination Port: it tells the model which lab service was attacked, not how
  an attack behaves.
* Init_Win_bytes_*: the initial TCP window identifies the sender's operating
  system or tool, so a model can memorise the lab's attacking machine.
* Flag counts: CICFlowMeter's values are 0/1 and do not count flags.
* Bulk columns (always 0) and exact copies of other columns (Subflow *, Avg
  Segment Size, Fwd Header Length.1, Packet Length Variance).
"""

import math

import numpy as np

FEATURES = [
    "Flow Duration",
    "Total Fwd Packets", "Total Backward Packets",
    "Total Length of Fwd Packets", "Total Length of Bwd Packets",
    "Fwd Packet Length Max", "Fwd Packet Length Min",
    "Fwd Packet Length Mean", "Fwd Packet Length Std",
    "Bwd Packet Length Max", "Bwd Packet Length Min",
    "Bwd Packet Length Mean", "Bwd Packet Length Std",
    "Flow Bytes/s", "Flow Packets/s",
    "Flow IAT Mean", "Flow IAT Std", "Flow IAT Max", "Flow IAT Min",
    "Fwd IAT Total", "Fwd IAT Mean", "Fwd IAT Std", "Fwd IAT Max", "Fwd IAT Min",
    "Bwd IAT Total", "Bwd IAT Mean", "Bwd IAT Std", "Bwd IAT Max", "Bwd IAT Min",
    "Fwd Header Length", "Bwd Header Length",
    "Fwd Packets/s", "Bwd Packets/s",
    "Min Packet Length", "Max Packet Length",
    "Packet Length Mean", "Packet Length Std",
    "Down/Up Ratio", "Average Packet Size",
    "act_data_pkt_fwd", "min_seg_size_forward",
    "Active Mean", "Active Std", "Active Max", "Active Min",
    "Idle Mean", "Idle Std", "Idle Max", "Idle Min",
]
_INDEX = {name: i for i, name in enumerate(FEATURES)}

IDLE_THRESHOLD_US = 5_000_000
UDP_HEADER_BYTES = 8
# Ethernet pads a bare 54-byte TCP ACK to 60 bytes. CICFlowMeter counted those
# 6 bytes as payload.
ETHERNET_PADDING_BYTES = 6


def canonicalize(X: np.ndarray, is_udp: np.ndarray) -> np.ndarray:
    """
    Remove capture artefacts from CICFlowMeter rows (columns = FEATURES).

    Applied to dataset rows and to live flows alike:
    * a direction whose largest payload is the 6 padding bytes carried no data;
    * UDP header sizes are set to 8 bytes per packet, because CICIDS2017 holds
      left-over TCP values there.
    """
    X = np.array(X, dtype=np.float64, ndmin=2)
    col = _INDEX

    for side, total in (("Fwd", "Total Length of Fwd Packets"),
                        ("Bwd", "Total Length of Bwd Packets")):
        name = f"{side} Packet Length"
        only_padding = X[:, col[f"{name} Max"]] == ETHERNET_PADDING_BYTES
        for c in (f"{name} Max", f"{name} Mean", f"{name} Std", total):
            X[only_padding, col[c]] = 0
        if side == "Fwd":
            X[only_padding, col["act_data_pkt_fwd"]] = 0
        smallest = col[f"{name} Min"]
        X[X[:, smallest] == ETHERNET_PADDING_BYTES, smallest] = 0

    only_padding = X[:, col["Max Packet Length"]] == ETHERNET_PADDING_BYTES
    for c in ("Max Packet Length", "Packet Length Mean", "Packet Length Std",
              "Average Packet Size", "Flow Bytes/s"):
        X[only_padding, col[c]] = 0
    smallest = col["Min Packet Length"]
    X[X[:, smallest] == ETHERNET_PADDING_BYTES, smallest] = 0

    udp = np.asarray(is_udp, dtype=bool)
    X[udp, col["Fwd Header Length"]] = UDP_HEADER_BYTES * X[udp, col["Total Fwd Packets"]]
    X[udp, col["Bwd Header Length"]] = UDP_HEADER_BYTES * X[udp, col["Total Backward Packets"]]
    X[udp, col["min_seg_size_forward"]] = UDP_HEADER_BYTES
    return X


class RunningStats:
    """Count, total, min, max, mean and sample std without storing the values."""

    __slots__ = ("n", "total", "min", "max", "_mean", "_m2")

    def __init__(self):
        self.n = 0
        self.total = 0.0
        self.min = 0.0
        self.max = 0.0
        self._mean = 0.0
        self._m2 = 0.0

    def add(self, value: float):
        if self.n == 0:
            self.min = self.max = value
        else:
            self.min = min(self.min, value)
            self.max = max(self.max, value)
        self.n += 1
        self.total += value
        delta = value - self._mean
        self._mean += delta / self.n
        self._m2 += delta * (value - self._mean)

    @property
    def mean(self) -> float:
        return self._mean

    @property
    def std(self) -> float:
        return math.sqrt(self._m2 / (self.n - 1)) if self.n > 1 else 0.0


class FlowState:
    """One bidirectional flow. "Forward" is the direction of its first packet."""

    def __init__(self, pkt: dict):
        self.src_ip, self.dst_ip = pkt["src_ip"], pkt["dst_ip"]
        self.src_port, self.dst_port = pkt.get("src_port"), pkt.get("dst_port")
        self.protocol = pkt.get("protocol")
        self.start = self.last = pkt["timestamp"]
        self.lengths = RunningStats()
        self.fwd_lengths, self.bwd_lengths = RunningStats(), RunningStats()
        self.iat, self.fwd_iat, self.bwd_iat = RunningStats(), RunningStats(), RunningStats()
        self.fwd_last = self.bwd_last = None
        self.fwd_header = self.bwd_header = 0
        self.min_fwd_header = None
        self.fwd_data_packets = 0
        self.active, self.idle = RunningStats(), RunningStats()
        self.active_start = self.start
        # Bookkeeping for FlowAggregator
        self.scored_packets = 0
        self.scored_at = self.start

        self.lengths.add(pkt["payload_len"])  # CICFlowMeter counts packet 1 twice
        self.add(pkt)

    @property
    def packets(self) -> int:
        return self.fwd_lengths.n + self.bwd_lengths.n

    def add(self, pkt: dict):
        now, payload, header = pkt["timestamp"], pkt["payload_len"], pkt["header_len"]
        if self.packets:
            gap = max(0.0, (now - self.last) * 1e6)
            self.iat.add(gap)
            if gap > IDLE_THRESHOLD_US:
                active = (self.last - self.active_start) * 1e6
                if active > 0:
                    self.active.add(active)
                self.idle.add(gap)
                self.active_start = now
        self.lengths.add(payload)

        if (pkt["src_ip"], pkt.get("src_port")) == (self.src_ip, self.src_port):
            if self.fwd_last is not None:
                self.fwd_iat.add(max(0.0, (now - self.fwd_last) * 1e6))
                if payload > 0:
                    self.fwd_data_packets += 1
            self.fwd_last = now
            self.fwd_lengths.add(payload)
            self.fwd_header += header
            self.min_fwd_header = (header if self.min_fwd_header is None
                                   else min(self.min_fwd_header, header))
        else:
            if self.bwd_last is not None:
                self.bwd_iat.add(max(0.0, (now - self.bwd_last) * 1e6))
            self.bwd_last = now
            self.bwd_lengths.add(payload)
            self.bwd_header += header
        self.last = max(self.last, now)

    def meta(self) -> dict:
        return {"src_ip": self.src_ip, "dst_ip": self.dst_ip,
                "src_port": self.src_port, "dst_port": self.dst_port,
                "protocol": self.protocol}

    def features(self) -> dict | None:
        """
        Feature dict, or None when the flow cannot be described: a single
        packet has no duration or rate, and such rows are absent from the
        training data. The signature rules cover those packets.
        """
        duration = (self.last - self.start) * 1e6
        if self.packets < 2 or duration <= 0:
            return None
        seconds = duration / 1e6
        fwd, bwd = self.fwd_lengths, self.bwd_lengths
        values = {
            "Flow Duration": duration,
            "Total Fwd Packets": fwd.n,
            "Total Backward Packets": bwd.n,
            "Total Length of Fwd Packets": fwd.total,
            "Total Length of Bwd Packets": bwd.total,
            "Flow Bytes/s": (fwd.total + bwd.total) / seconds,
            "Flow Packets/s": self.packets / seconds,
            "Fwd IAT Total": self.fwd_iat.total,
            "Bwd IAT Total": self.bwd_iat.total,
            "Fwd Header Length": self.fwd_header,
            "Bwd Header Length": self.bwd_header,
            "Fwd Packets/s": fwd.n / seconds,
            "Bwd Packets/s": bwd.n / seconds,
            "Min Packet Length": self.lengths.min,
            "Max Packet Length": self.lengths.max,
            "Packet Length Mean": self.lengths.mean,
            "Packet Length Std": self.lengths.std,
            "Down/Up Ratio": bwd.n // fwd.n,
            "Average Packet Size": self.lengths.total / self.packets,
            "act_data_pkt_fwd": self.fwd_data_packets,
            "min_seg_size_forward": self.min_fwd_header,
        }
        for prefix, stats in (("Fwd Packet Length", fwd), ("Bwd Packet Length", bwd),
                              ("Flow IAT", self.iat), ("Fwd IAT", self.fwd_iat),
                              ("Bwd IAT", self.bwd_iat),
                              ("Active", self.active), ("Idle", self.idle)):
            values[f"{prefix} Mean"] = stats.mean
            values[f"{prefix} Std"] = stats.std
            values[f"{prefix} Max"] = stats.max
            values[f"{prefix} Min"] = stats.min

        row = canonicalize([[values[name] for name in FEATURES]], [self.protocol == "UDP"])[0]
        return dict(zip(FEATURES, row.tolist(), strict=True))
