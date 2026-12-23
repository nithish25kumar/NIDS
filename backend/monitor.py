"""
monitor.py
==========
Starts and stops the two traffic sources: live capture and CSV replay.
Only one runs at a time.
"""

import threading
import time

import config
from capture.flow_aggregator import FlowAggregator
from capture.replay import replay_csv
from capture.sniffer import LiveSniffer


class Monitor:
    def __init__(self, engine):
        self.engine = engine
        self.mode = None
        self.error = None
        self._stop = threading.Event()
        self._thread = None
        self._lock = threading.Lock()

    @property
    def active(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start_live(self, interface: str = None):
        self._start("live", self._live, interface)

    def start_replay(self, csv_path: str, speed: float):
        self._start("replay", replay_csv, csv_path, self.engine, speed, None, self._stop)

    def stop(self):
        self._stop.set()
        thread = self._thread
        if thread:
            thread.join(timeout=10)

    def _start(self, mode: str, target, *args):
        with self._lock:
            if self.active:
                raise RuntimeError("Monitoring already active")
            self.mode, self.error = mode, None
            self._stop.clear()
            self._thread = threading.Thread(target=self._run, args=(target, *args), daemon=True)
            self._thread.start()

    def _run(self, target, *args):
        try:
            target(*args)
        except Exception as e:
            self.error = str(e)
            print(f"[monitor] {self.mode} stopped with error: {e}")

    def _live(self, interface: str = None):
        aggregator = FlowAggregator()

        def on_packet(pkt: dict):
            aggregator.add_packet(pkt)
            self.engine.process_packet(pkt)

        sniffer = LiveSniffer(on_packet=on_packet, interface=interface)
        sniffer.start()
        try:
            while not self._stop.wait(config.FLOW_POLL_SECONDS):
                if not sniffer.running:
                    raise RuntimeError("Packet capture stopped. It needs root and a valid interface.")
                now = time.time()
                self.engine.process_flows(aggregator.poll(now), now)
        finally:
            sniffer.stop()
            self.engine.process_flows(aggregator.flush_all(), time.time())
