import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "models", "shieldx_model.joblib")
DB_PATH = os.environ.get("IDS_DB_PATH", os.path.join(BASE_DIR, "db", "ids.db"))
DATABASE_URL = f"sqlite:///{DB_PATH}"

# JWT auth
SECRET_KEY = os.environ.get("IDS_SECRET_KEY", "dev-secret-change-me-before-deploying")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 12

# Demo credentials (final-year project scope — swap for a real user table
# with hashed passwords if you want to go further)
DEMO_USERNAME = "admin"
DEMO_PASSWORD = os.environ.get("IDS_PASSWORD", "changeme123")

# Network interface for live capture (Scapy). None = ask scapy to pick default.
CAPTURE_INTERFACE = os.environ.get("IDS_INTERFACE", None)

# Flow boundaries. FLOW_TIMEOUT_SECONDS is CICFlowMeter's value, which the model
# was trained with. The other two only decide how early a flow is scored.
FLOW_TIMEOUT_SECONDS = 120.0
FLOW_QUIET_SECONDS = 2.0      # score a flow once it has been silent this long
FLOW_RESCORE_SECONDS = 10.0   # score a flow that never pauses this often
FLOW_POLL_SECONDS = 0.5
MAX_ACTIVE_FLOWS = 100_000

# Repeats of one alert (same source, target and attack) within this time are
# counted instead of stored, so a flood does not become thousands of alerts.
ALERT_COOLDOWN_SECONDS = 10.0

# Simple signature engine thresholds
PORT_SCAN_UNIQUE_PORT_THRESHOLD = 15   # distinct dst ports from one src IP within window
SYN_FLOOD_PACKET_THRESHOLD = 100       # SYN packets from one src IP within window
KNOWN_MALICIOUS_IPS = set()            # populate with a threat-intel feed if you want
