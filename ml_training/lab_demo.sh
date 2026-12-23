#!/usr/bin/env bash
# lab_demo.sh — validate live detection inside an isolated network namespace.
#
# Creates a throwaway namespace "shieldx-lab" connected to the host by a single
# virtual link, with no route to any other network. ShieldX captures on that
# link while the script generates:
#   * ordinary web traffic (curl to a local server), to measure false alarms;
#   * a port sweep with nmap, which should be flagged as PortScan;
#   * an HTTP request flood with hping3, which should be flagged as a DoS.
#
# Everything stays on this machine. Run only on a host you own.
#
#   sudo ./lab_demo.sh            # needs root for packet capture and namespaces
#
# Requires: python with the backend deps, nmap, hping3, iproute2.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND="$HERE/../backend"
PY="${PYTHON:-python3}"
NS=shieldx-lab
HOST_IP=10.123.0.1
LAB_IP=10.123.0.2
PORT=8080
DB="$(mktemp -u /tmp/shieldx-lab-XXXX.db)"

cleanup() {
  [ -n "${BACK_PID:-}" ] && kill "$BACK_PID" 2>/dev/null || true
  [ -n "${SRV_PID:-}" ] && kill "$SRV_PID" 2>/dev/null || true
  ip netns del "$NS" 2>/dev/null || true
  ip link del veth-host 2>/dev/null || true
  rm -f "$DB"
}
trap cleanup EXIT

echo "== building isolated lab network =="
ip netns add "$NS"
ip link add veth-host type veth peer name veth-lab
ip link set veth-lab netns "$NS"
ip addr add "$HOST_IP/24" dev veth-host
ip link set veth-host up
ip netns exec "$NS" ip addr add "$LAB_IP/24" dev veth-lab
ip netns exec "$NS" ip link set veth-lab up
ip netns exec "$NS" ip link set lo up
# No default route is added, so the namespace can reach only the host link.

echo "== starting a local web server the lab can talk to =="
( cd "$HERE" && "$PY" -m http.server "$PORT" --bind "$HOST_IP" >/dev/null 2>&1 ) &
SRV_PID=$!
sleep 1

echo "== starting ShieldX, capturing on veth-host =="
export IDS_DB_PATH="$DB" IDS_INTERFACE=veth-host
( cd "$BACKEND" && "$PY" -c "
import time, main
main.monitor.start_live(interface='veth-host')
print('capturing...', flush=True)
time.sleep(600)
" ) &
BACK_PID=$!
sleep 3
TOKEN=$(cd "$BACKEND" && "$PY" -c "import auth; print(auth.create_access_token('admin'))")

run() { ip netns exec "$NS" "$@"; }

echo "== 1/3 ordinary web traffic (baseline for false alarms) =="
for i in $(seq 1 40); do run curl -s -o /dev/null "http://$HOST_IP:$PORT/" || true; done

echo "== 2/3 port sweep (expect: PortScan) =="
run nmap -T4 -p 1-1000 "$HOST_IP" >/dev/null 2>&1 || true

echo "== 3/3 SYN flood to the web port (expect: a DoS/flood alert) =="
run timeout 6 hping3 -S -p "$PORT" --flood "$HOST_IP" >/dev/null 2>&1 || true

echo "== waiting for flows to be scored =="
sleep 6

echo
echo "== what ShieldX detected =="
cd "$BACKEND" && "$PY" -c "
import os, collections, config
from db.database import SessionLocal, Alert
db = SessionLocal()
rows = db.query(Alert).all()
by = collections.Counter((r.detection_type, r.rule_or_label) for r in rows)
print(f'{len(rows)} alerts')
for (kind, label), n in by.most_common():
    print(f'  {n:5d}  {kind:9s} {label}')
"
