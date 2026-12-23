# ShieldX backend: FastAPI + the trained flow classifier.
FROM python:3.12-slim

# libpcap is needed for live capture (Scapy). Harmless for replay-only use.
RUN apt-get update && apt-get install -y --no-install-recommends libpcap0.8 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000
# Train the model first (ml_training/train_model.py) so models/ is populated,
# or mount it at runtime. The API still starts without it and reports
# ml_model_loaded=false.
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
