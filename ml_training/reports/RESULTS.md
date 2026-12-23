# ShieldX detection results

Every number here is produced by the code in this repository and can be
regenerated. The model is `backend/models/shieldx_model.joblib`; the scripts are
`ml_training/train_model.py`, `ml_training/evaluate.py` and `ml_training/lab_demo.sh`.

The model uses only the 49 flow features that the live capture pipeline can
compute from packets (see `backend/capture/flow_features.py`). Features that
identify the lab rather than the attack — destination port and the initial TCP
window size — are deliberately left out, so the scores reflect attack behaviour,
not memorised addresses.

## 1. Held-out CICIDS2017 (same network it trained on)

565,548 flows the model never saw during training.

| Metric | Value |
|---|---|
| Accuracy | 98.87% |
| Always-answer-BENIGN baseline | 80.32% |
| Macro F1 (every class counts equally) | 0.900 |
| Attack flows caught | 98.02% |
| Benign flows wrongly flagged | 0.92% |
| Alerts that are real attacks (precision) | 96.31% |

13.4% of the held-out flows are exact duplicates of training flows (a known
property of CICIDS2017). With those removed, accuracy is 99.88% and macro F1
is 0.944 — so the score is not an artefact of duplication.

## 2. CSE-CIC-IDS2018 (a different network, never trained on)

16,137,169 flows from a completely separate capture. This is the honest test of
whether the model learned attacks or just one network.

| Metric | Value |
|---|---|
| Accuracy | 83.33% |
| Always-answer-BENIGN baseline | 82.98% |
| Attack flows caught | 14.44% |
| Benign flows wrongly flagged | 0.045% |
| Alerts that are real attacks (precision) | 98.52% |

**Recall falls from 98% to 14% on an unseen network.** It holds up for
slow DoS (slowloris 78%, GoldenEye 24%) but collapses for volumetric and
brute-force attacks whose exact packet sizes and timing differ between the two
captures. When it does alert, it is still right 98.5% of the time — it stays
cautious rather than raising false alarms.

This matches the published literature on cross-dataset intrusion detection,
where models trained on one capture generalise poorly to another. It is the
single most important result in this project: a 99% number from one dataset
says little about a real deployment.

![Recall per attack, 2017 vs 2018](recall_2017_vs_2018.png)

## 3. Live capture (isolated lab)

`ml_training/lab_demo.sh` builds a throwaway network namespace with no route out,
captures live on the virtual link, and generates traffic. From one run:

| Traffic generated | ShieldX detected |
|---|---|
| 40 ordinary HTTP requests | no alerts (no false alarms) |
| `nmap` port sweep | Port Scan (signature) |
| `hping3` SYN flood | SYN Flood (signature) + DDoS (ML model) |

This exercises the full path — real packets, flow assembly, signature rules and
the ML model — not a CSV replay.

## How to reproduce

```bash
cd ml_training
pip install -r requirements.txt
# put the 8 CICIDS2017 CSVs in data/ and the 10 CSE-CIC-IDS2018 CSVs in data_2018/
python train_model.py        # writes backend/models/shieldx_model.joblib
python evaluate.py 2017       # section 1
python evaluate.py 2018       # section 2
sudo PYTHON=$(which python) ./lab_demo.sh   # section 3
```
