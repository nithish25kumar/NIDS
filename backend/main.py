"""
main.py
=======
Entry point for the Network IDS backend.

Run with:
    uvicorn main:app --reload --host 0.0.0.0 --port 8000

Live packet capture (mode=live in /api/monitor/start) requires root:
    sudo -E $(which uvicorn) main:app --host 0.0.0.0 --port 8000
"""

import asyncio
import os

from fastapi import Depends, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import desc
from sqlalchemy.orm import Session

import auth
from api.websocket_manager import manager
from db.database import Alert, get_db, init_db
from detection.engine import DetectionEngine
from monitor import Monitor

app = FastAPI(title="Network IDS API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten this before any real deployment
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()

engine = DetectionEngine(on_alert=lambda alert: manager.broadcast({"type": "alert", "data": alert}))
monitor = Monitor(engine)


@app.on_event("startup")
async def on_startup():
    manager.bind_loop(asyncio.get_event_loop())


# ---------------- Auth ----------------

@app.post("/api/auth/login")
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    if not auth.authenticate_user(form_data.username, form_data.password):
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    token = auth.create_access_token(form_data.username)
    return {"access_token": token, "token_type": "bearer"}


# ---------------- Alerts ----------------

@app.get("/api/alerts")
def get_alerts(
    limit: int = 100,
    severity: str | None = None,
    db: Session = Depends(get_db),
    user: str = Depends(auth.get_current_user),
):
    query = db.query(Alert).order_by(desc(Alert.timestamp))
    if severity:
        query = query.filter(Alert.severity == severity)
    rows = query.limit(limit).all()
    return [r.to_dict() for r in rows]


@app.get("/api/stats")
def get_stats(db: Session = Depends(get_db), user: str = Depends(auth.get_current_user)):
    total = db.query(Alert).count()
    critical = db.query(Alert).filter(Alert.severity == "critical").count()
    warning = db.query(Alert).filter(Alert.severity == "warning").count()
    return {
        "total_alerts": total,
        "critical": critical,
        "warning": warning,
        "monitoring_active": monitor.active,
        "monitoring_mode": monitor.mode,
        "monitoring_error": monitor.error,
        "ml_model_loaded": engine.ml.ready,
    }


# ---------------- Monitoring control ----------------

@app.post("/api/monitor/start")
def start_monitor(mode: str = "live", csv_path: str | None = None, speed: float = 15.0,
                  user: str = Depends(auth.get_current_user)):
    if mode not in ("live", "replay"):
        raise HTTPException(status_code=400, detail="mode must be 'live' or 'replay'")
    if mode == "replay" and not (csv_path and os.path.isfile(csv_path)):
        raise HTTPException(status_code=400, detail="replay mode needs csv_path, an existing CSV file")
    try:
        if mode == "live":
            monitor.start_live()
        else:
            monitor.start_replay(csv_path, speed)
    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return {"status": "started", "mode": mode}


@app.post("/api/monitor/stop")
def stop_monitor(user: str = Depends(auth.get_current_user)):
    monitor.stop()
    return {"status": "stopped"}


# ---------------- WebSocket ----------------

@app.websocket("/ws/alerts")
async def websocket_alerts(ws: WebSocket, token: str = ""):
    if auth.username_from_token(token) is None:
        await ws.close(code=1008)
        return
    await manager.connect(ws)
    try:
        while True:
            await ws.receive_text()  # keep-alive; client doesn't need to send anything meaningful
    except WebSocketDisconnect:
        manager.disconnect(ws)


@app.get("/api/health")
def health():
    return {"status": "ok", "ml_model_loaded": engine.ml.ready}
