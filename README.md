# 🛡️ ShieldX – ML-Powered Network Intrusion Detection System

**ShieldX** is a real-time Network Intrusion Detection System (IDS) with a **Flutter** mobile dashboard and a **FastAPI + Machine Learning** backend. It captures and classifies network traffic on the fly, flagging malicious activity — DDoS, port scans, brute force, web attacks, and more — and streams live alerts straight to your phone.

Built as a final-year project, ShieldX combines a trained **Random Forest classifier** (on the real-world **CICIDS2017** dataset, 2.8M+ labeled network flows) with a lightweight signature engine, wrapped in a clean, modern monitoring UI.

The model uses only features that can be computed from live packets, so the same
classifier works on captured traffic and on a CSV replay. On held-out CICIDS2017
flows it catches **98% of attacks at a 0.9% false-alarm rate**; evaluated on a
**different** network it has never seen (CSE-CIC-IDS2018, 16M flows) recall drops
to 14%, which is the honest measure of how far it generalises. Full numbers and
how to reproduce them: [`ml_training/reports/RESULTS.md`](ml_training/reports/RESULTS.md).

---

🧑‍💻 Developed By

**Nithish Kumar K**
Final Year Project — Network Security / Machine Learning
📧 [your email here]
🔗 [your LinkedIn here]

---

## 🚀 Features

* 🤖 **ML-based flow classification** — Random Forest trained on CICIDS2017, detecting 9+ attack categories (DDoS, PortScan, Brute Force, Web Attacks, Botnet, Infiltration, Heartbleed, and more)
* 📡 **Two monitoring modes** — live packet capture (via Scapy) or CSV replay for repeatable demos
* ⚡ **Real-time alerts** — pushed to the app instantly over WebSocket as traffic is classified
* 📊 **Live stats dashboard** — total alerts, critical/warning counts, model status, at a glance
* 🔍 **Alert history & filtering** — browse past detections, filter by severity
* 🔐 **JWT-based authentication** — secured API access
* 🚦 **Signature-based rules** — catches obvious patterns (port scans, SYN floods) alongside the ML model
* 🧠 **Explainable alerts** — each ML alert lists the flow features that drove it, shown in the app
* 📈 **Honest evaluation** — scored on held-out CICIDS2017 and on an unseen dataset (CSE-CIC-IDS2018), with a reproducible pipeline

## 🔧 Tech Stack

**Frontend**
* **Flutter** — cross-platform mobile dashboard
* **Provider** — state management
* **fl_chart** — live stats visualization
* **web_socket_channel** — real-time alert streaming

**Backend**
* **FastAPI** — REST API + WebSocket server
* **Scapy** — live packet capture
* **SQLAlchemy + SQLite** — alert persistence
* **python-jose / passlib** — JWT auth

**Machine Learning**
* **scikit-learn** (Random Forest Classifier)
* **pandas / numpy** — data preprocessing
* Trained on **CICIDS2017** (Canadian Institute for Cybersecurity, UNB)

---

## 🏁 Getting Started

Full setup instructions — including backend setup, training the ML model on CICIDS2017, and running the Flutter app on an Android emulator — are in [`SHIELDX_SETUP_GUIDE.md`](./SHIELDX_SETUP_GUIDE.md).

Quick version:
```bash
# Backend
cd backend
python3.12 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Frontend
flutter pub get
flutter run
```

**Default login:** `admin` / `changeme123` (override with the `IDS_PASSWORD` environment variable)

---

## ⚠️ Known Limitations

* **Generalisation.** Recall is 98% on the network it trained on but 14% on an unseen one (see RESULTS.md). The model recognises attacks as they looked in CICIDS2017, not attacks in general. This is the honest limitation to discuss, not hide.
* Live packet capture requires root and a real interface — use **replay mode** or `ml_training/lab_demo.sh` to demo without one.
* Rare classes (Heartbleed, Infiltration) have very few training samples, which limits their recall.
* Live capture rebuilds flow features from scratch (`backend/capture/flow_features.py`); they approximate CICFlowMeter but are not identical.
* Single demo account, meant for a project demo, not production.
