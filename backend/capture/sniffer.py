"""
sniffer.py
==========
Live packet capture using Scapy. Requires elevated privileges to run
(root on Linux/macOS, or Npcap + admin on Windows).

Each packet is normalized into a small dict and handed to a callback, which
main.py forwards to the SignatureEngine (immediate per-packet checks) and the
FlowAggregator (features for the ML model).
"""

from scapy.all import IP, TCP, UDP, AsyncSniffer

import config


def packet_to_meta(pkt) -> dict | None:
    """
    Payload and header sizes come from the IP/TCP/UDP length fields, not from
    len(pkt), which would also count link-layer headers and Ethernet padding.
    """
    if IP not in pkt:
        return None

    ip = pkt[IP]
    ip_payload = max(0, (ip.len or len(ip)) - (ip.ihl or 5) * 4)
    meta = {
        "timestamp": float(pkt.time),
        "src_ip": ip.src,
        "dst_ip": ip.dst,
        "src_port": None,
        "dst_port": None,
        "protocol": "OTHER",
        "flags": frozenset(),
        "header_len": 0,
        "payload_len": ip_payload,
    }

    if TCP in pkt:
        tcp = pkt[TCP]
        header = (tcp.dataofs or 5) * 4
        meta.update(protocol="TCP", src_port=int(tcp.sport), dst_port=int(tcp.dport),
                    flags=frozenset(str(tcp.flags)), header_len=header,
                    payload_len=max(0, ip_payload - header))
    elif UDP in pkt:
        udp = pkt[UDP]
        meta.update(protocol="UDP", src_port=int(udp.sport), dst_port=int(udp.dport),
                    header_len=8, payload_len=max(0, ip_payload - 8))
    return meta


class LiveSniffer:
    """
    sniffer = LiveSniffer(on_packet=my_callback)
    sniffer.start()   # returns at once, capture runs in its own thread
    sniffer.stop()    # stops even when no further packet arrives
    """

    def __init__(self, on_packet, interface: str = None):
        self.on_packet = on_packet
        self.interface = interface or config.CAPTURE_INTERFACE
        self._sniffer = None

    def _handle(self, pkt):
        meta = packet_to_meta(pkt)
        if meta:
            self.on_packet(meta)

    def start(self):
        self._sniffer = AsyncSniffer(iface=self.interface, filter="ip", prn=self._handle, store=False)
        self._sniffer.start()

    @property
    def running(self) -> bool:
        return self._sniffer is not None and self._sniffer.thread.is_alive()

    def stop(self):
        if self.running and getattr(self._sniffer, "stop_cb", None):
            self._sniffer.stop()
