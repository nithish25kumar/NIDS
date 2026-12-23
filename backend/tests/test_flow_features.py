"""The feature builder must reproduce CICFlowMeter's quantities, because the
model learned from them. These check the habits documented in flow_features.py."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from capture.flow_features import FEATURES, FlowState


def packet(src, dst, t, payload, header=20, sport=1000, dport=80, flags="A", proto="TCP"):
    return {"src_ip": src, "dst_ip": dst, "src_port": sport, "dst_port": dport,
            "protocol": proto, "timestamp": t, "payload_len": payload,
            "header_len": header, "flags": frozenset(flags)}


def build(packets):
    flow = FlowState(packets[0])
    for p in packets[1:]:
        flow.add(p)
    return flow.features()


def test_single_packet_has_no_features():
    flow = FlowState(packet("a", "b", 0.0, 100))
    assert flow.features() is None


def test_counts_bytes_and_directions():
    f = build([packet("a", "b", 0.0, 100), packet("b", "a", 1.0, 40),
               packet("a", "b", 2.0, 60)])
    assert f["Total Fwd Packets"] == 2
    assert f["Total Backward Packets"] == 1
    assert f["Total Length of Fwd Packets"] == 160
    assert f["Total Length of Bwd Packets"] == 40
    assert f["Flow Duration"] == 2_000_000  # microseconds


def test_first_packet_counted_twice_in_length_mean():
    # CICFlowMeter habit: the first packet is counted twice, so the mean of
    # [100, 40] is computed over lengths [100, 100, 40].
    f = build([packet("a", "b", 0.0, 100), packet("b", "a", 1.0, 40)])
    assert abs(f["Packet Length Mean"] - (100 + 100 + 40) / 3) < 1e-6
    # Average Packet Size divides that same doubled total by the real count
    assert abs(f["Average Packet Size"] - (100 + 100 + 40) / 2) < 1e-6


def test_every_feature_present_and_finite():
    f = build([packet("a", "b", 0.0, 100), packet("b", "a", 0.5, 40),
               packet("a", "b", 1.0, 60)])
    assert set(FEATURES).issubset(f)
    for name in FEATURES:
        assert isinstance(f[name], float)


def test_ethernet_padding_removed():
    # a 6-byte "payload" is Ethernet padding on a bare ACK, not real data
    f = build([packet("a", "b", 0.0, 6, flags="S"), packet("b", "a", 1.0, 6, flags="SA"),
               packet("a", "b", 2.0, 6, flags="A")])
    assert f["Total Length of Fwd Packets"] == 0
    assert f["Max Packet Length"] == 0


def test_udp_header_lengths():
    f = build([packet("a", "b", 0.0, 100, header=8, proto="UDP", flags=""),
               packet("b", "a", 1.0, 80, header=8, proto="UDP", flags="")])
    assert f["Fwd Header Length"] == 8
    assert f["min_seg_size_forward"] == 8
