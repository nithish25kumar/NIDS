"""
flow_aggregator.py
===================
Groups live packets into bidirectional flows and hands their features (see
flow_features.py) to the ML detector.

Flow boundaries match CICFlowMeter's, because the model learned from flows cut
that way: a flow ends at its first FIN packet or after 120 seconds.

Waiting 120 seconds would make alerts late, so a flow that has gone quiet, or
that has been running for a while, is also scored early. An early score does
not end the flow: if more packets arrive, it is scored again with the full
picture.
"""

import threading

import config
from capture.flow_features import FlowState


class FlowAggregator:
    """
    Call add_packet() for every packet and poll(now) on a timer. poll returns
    feature dicts, each with a "_meta" entry, ready for the detection engine.
    `now` is on the same clock as the packet timestamps.
    """

    def __init__(self, quiet_seconds: float = None, timeout_seconds: float = None,
                 rescore_seconds: float = None, max_flows: int = None):
        self.quiet = config.FLOW_QUIET_SECONDS if quiet_seconds is None else quiet_seconds
        self.timeout = config.FLOW_TIMEOUT_SECONDS if timeout_seconds is None else timeout_seconds
        self.rescore = config.FLOW_RESCORE_SECONDS if rescore_seconds is None else rescore_seconds
        self.max_flows = max_flows or config.MAX_ACTIVE_FLOWS
        self._flows: dict[tuple, FlowState] = {}
        self._finished: list[FlowState] = []
        self._lock = threading.Lock()  # sniffer thread adds, flusher thread polls

    @staticmethod
    def _flow_key(pkt: dict) -> tuple:
        a = (pkt["src_ip"], pkt.get("src_port") or 0)
        b = (pkt["dst_ip"], pkt.get("dst_port") or 0)
        return (min(a, b), max(a, b), pkt.get("protocol"))

    def add_packet(self, pkt: dict):
        key = self._flow_key(pkt)
        with self._lock:
            flow = self._flows.get(key)
            if flow is not None and pkt["timestamp"] - flow.start > self.timeout:
                self._finished.append(self._flows.pop(key))
                flow = None
            if flow is None:
                if len(self._flows) >= self.max_flows:
                    # Oldest flow first: dicts keep insertion order
                    self._finished.append(self._flows.pop(next(iter(self._flows))))
                flow = self._flows[key] = FlowState(pkt)
            else:
                flow.add(pkt)
            if "F" in pkt.get("flags", ()):
                self._finished.append(self._flows.pop(key))

    def poll(self, now: float) -> list[dict]:
        """Features of flows that ended, went quiet, or are due another look."""
        with self._lock:
            ready, self._finished = self._finished, []
            for key, flow in list(self._flows.items()):
                if now - flow.start > self.timeout and now - flow.last > self.quiet:
                    ready.append(self._flows.pop(key))
                elif flow.packets > flow.scored_packets and (
                    now - flow.last >= self.quiet or now - flow.scored_at >= self.rescore
                ):
                    ready.append(flow)
            return self._describe(ready, now)

    def flush_all(self) -> list[dict]:
        """End every flow. Used when monitoring stops."""
        with self._lock:
            ready = self._finished + list(self._flows.values())
            self._finished, self._flows = [], {}
            return self._describe(ready, 0.0)

    @staticmethod
    def _describe(flows: list[FlowState], now: float) -> list[dict]:
        results = []
        for flow in flows:
            if flow.packets == flow.scored_packets:
                continue  # nothing new since the last score
            flow.scored_packets, flow.scored_at = flow.packets, now
            features = flow.features()
            if features is not None:
                features["_meta"] = flow.meta()
                results.append(features)
        return results
