# ShieldX: ML-powered network intrusion detection

[![CI](https://github.com/nithish25kumar/network-intrusion-detection-system-ShieldX-/actions/workflows/ci.yml/badge.svg)](https://github.com/nithish25kumar/network-intrusion-detection-system-ShieldX-/actions/workflows/ci.yml)

ShieldX watches network traffic, classifies each flow with a Random Forest, and sends alerts to a Flutter app in real time. Every ML alert comes with the reasons it fired.

**[Watch the demo video](https://drive.google.com/file/d/1-b_L0dHKlANm0LCIQKp_zXSs9TVyVVrB/view)**

<p>
  <img src="docs/screenshots/dashboard.png" width="31%" alt="Dashboard with alert totals, alerts over time and attack types">
  <img src="docs/screenshots/alerts.png" width="31%" alt="Alert list with search and severity filters">
  <img src="docs/screenshots/alert-detail.png" width="31%" alt="Alert detail showing why the alert fired">
</p>

*Screenshots use sample alerts.*

## Features

- **Live detection.** Captures packets with Scapy, rebuilds flows and classifies them as they happen.
- **12 attack types.** Bot, DDoS, DoS GoldenEye, DoS Hulk, DoS Slowhttptest, DoS slowloris, FTP-Patator, SSH-Patator, Heartbleed, Infiltration, PortScan and Web Attack.
- **Signature rules.** Catch port scans and SYN floods alongside the model, even before a model is trained.
- **Explained alerts.** Each ML alert lists the flow features that contributed most, next to their typical value in safe traffic.
- **Dashboard.** Sensor status, alert totals, alerts over time, attack types and top sources, in light and dark themes.
- **Alert history.** Search by IP, attack or protocol, and filter by severity.
- **Replay mode.** Plays back a CICIDS2017 file, for a repeatable demo without root access.

## Results

| | Held-out CICIDS2017 | CSE-CIC-IDS2018 (never trained on) |
|---|---|---|
| Flows tested | 565,548 | 16,137,169 |
| Attack flows caught | **98.0%** | **14.4%** |
| Benign flows wrongly flagged | 0.92% | 0.045% |
| Alerts that are real attacks | 96.3% | 98.5% |

The second column matters as much as the first. The model recognises attacks as they looked on the network it learned from, and most of that does not carry over to a different network. A high score on one dataset says little about a real deployment.

Live capture was also tested in an isolated lab. An `nmap` scan and an `hping3` flood were both detected, and 40 ordinary HTTP requests raised no alerts.

Per-class numbers, method and steps to reproduce: [`ml_training/reports/RESULTS.md`](ml_training/reports/RESULTS.md).

## How it works

```mermaid
flowchart LR
    A[Live packets] --> B[Flow builder<br>49 features]
    A --> C[Signature rules]
    R[CICIDS2017 replay] --> D[Random Forest]
    B --> D
    D --> E[Alerts and reasons]
    C --> E
    E --> F[(SQLite)]
    E -->|WebSocket| G[Flutter app]
    F -->|REST API| G
```

- The model uses only the 49 features that live capture can compute from packets, so it sees the same inputs in training and in use.
- Destination port and initial TCP window size are left out, because they identify the lab rather than the attack.
- Most attack types have their own alert threshold, chosen on validation data. This keeps rare types such as Bot from producing mostly false alarms.

| Part | Built with |
|---|---|
| App | Flutter, Provider, fl_chart, web_socket_channel |
| Backend | FastAPI, Scapy, SQLAlchemy, SQLite, JWT login |
| Model | scikit-learn, pandas, NumPy |
| Delivery | Docker, GitHub Actions |

## Run it

You need Python 3.12, Flutter, an Android emulator, and the eight CICIDS2017 "MachineLearningCSV" files from the [Canadian Institute for Cybersecurity](https://www.unb.ca/cic/datasets/ids-2017.html).

**1. Train the model.** Put the CSV files in `ml_training/data/`, then run this from the repository root:

```bash
python3.12 -m venv backend/venv
source backend/venv/bin/activate
pip install -r backend/requirements.txt -r ml_training/requirements.txt
python ml_training/train_model.py
```

**2. Start the backend:**

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000
```

**3. Start the app** in a second terminal, from the repository root:

```bash
flutter pub get
flutter run
```

Log in with `admin` / `changeme123`. Set the `IDS_PASSWORD` environment variable before starting the backend to change the password.

**4. Replay a DDoS attack** in a third terminal, from the repository root:

```bash
F=ml_training/data/Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv
(head -1 $F; grep DDoS $F | head -2000) > /tmp/ddos.csv
./attack.sh start /tmp/ddos.csv 2
./attack.sh stop    # when you are done
```

`attack.sh` logs in with the default password, so edit it if you changed yours.

For live capture, Docker and pointing the app at another address, see [`SHIELDX_SETUP_GUIDE.md`](SHIELDX_SETUP_GUIDE.md).

## Tests

```bash
(cd backend && pip install pytest && pytest)
flutter test
```

GitHub Actions runs both, plus linting, on every push to `main` and every pull request.

## Limitations

- Detection drops sharply on networks unlike the training one, as the results show.
- Infiltration and Heartbleed have only 7 and 2 test flows, so their scores say little.
- Only about 43% of Bot flows and 53% of SSH-Patator flows are caught on the held-out data.
- Live capture needs root access. Its flow features approximate CICFlowMeter's and are not identical.
- There is one demo account and the default settings are not safe for production.

## Author

**Nithish Kumar K** · [GitHub](https://github.com/nithish25kumar)

Final-year project in network security and machine learning.
