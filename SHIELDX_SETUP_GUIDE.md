# ShieldX setup guide

Two parts run together: a Python backend that classifies traffic, and a Flutter
app that shows the alerts.

## 1. Backend

```bash
cd backend
python3.12 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

### Train the model

The trained model is not committed (it is rebuilt from data). You need the
CICIDS2017 "MachineLearningCSV" files.

```bash
cd ../ml_training
pip install -r requirements.txt
# download CICIDS2017 and put the 8 CSVs in ml_training/data/
#   https://www.unb.ca/cic/datasets/ids-2017.html
#   (the Kaggle mirror "cicids2017" is the same data)
python train_model.py
```

This writes `backend/models/shieldx_model.joblib` (about 5 MB). The backend runs
without it but reports `ml_model_loaded: false` and raises only signature alerts.

### Run the API

```bash
cd ../backend
export IDS_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
export IDS_PASSWORD="choose-a-password"     # default is changeme123
uvicorn main:app --host 0.0.0.0 --port 8000
```

Live packet capture needs root and a real interface:

```bash
sudo -E IDS_INTERFACE=eth0 $(which uvicorn) main:app --host 0.0.0.0 --port 8000
```

### Or run it in Docker

```bash
# from the repo root, after training the model
docker compose up --build
```

## 2. Flutter app

```bash
flutter pub get
flutter run
```

The app expects the backend at `http://10.0.2.2:8000` (the Android emulator's
alias for your machine's localhost). To point it elsewhere, edit
`kBackendBaseUrl` in `lib/services/api_service.dart`.

Default login: `admin` / `changeme123` (or whatever you set `IDS_PASSWORD` to).

## 3. See it work

**Replay a captured attack** (no root needed):

```bash
# Keep only the attack rows, so alerts start straight away.
# Use an absolute path: the backend opens the file, not this script.
F=ml_training/data/Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv
(head -1 $F; grep DDoS $F | head -2000) > /tmp/ddos.csv
./attack.sh start /tmp/ddos.csv 2
./attack.sh stop
```

**Validate live capture** in an isolated lab (Linux, root; needs nmap and hping3):

```bash
cd ml_training
sudo PYTHON=$(which python) ./lab_demo.sh
```

See `ml_training/reports/RESULTS.md` for measured accuracy.
