import datetime
import json
import os

from sqlalchemy import Column, DateTime, Float, Integer, String, create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

import config

os.makedirs(os.path.dirname(config.DB_PATH), exist_ok=True)

engine = create_engine(config.DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, index=True)
    source_ip = Column(String, index=True)
    destination_ip = Column(String)
    source_port = Column(Integer, nullable=True)
    destination_port = Column(Integer, nullable=True)
    protocol = Column(String, nullable=True)

    detection_type = Column(String)   # "signature" | "anomaly"
    rule_or_label = Column(String)    # e.g. "Port Scan" or ML predicted class
    severity = Column(String)         # "info" | "warning" | "critical"
    confidence = Column(Float, nullable=True)  # ML probability, null for signature hits
    description = Column(String, nullable=True)
    reasons = Column(String, nullable=True)     # JSON list from detection/explain.py

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat() + "Z",
            "source_ip": self.source_ip,
            "destination_ip": self.destination_ip,
            "source_port": self.source_port,
            "destination_port": self.destination_port,
            "protocol": self.protocol,
            "detection_type": self.detection_type,
            "rule_or_label": self.rule_or_label,
            "severity": self.severity,
            "confidence": self.confidence,
            "description": self.description,
            "reasons": json.loads(self.reasons or "[]"),
        }


class TrafficStat(Base):
    __tablename__ = "traffic_stats"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, index=True)
    packets_per_sec = Column(Float)
    bytes_per_sec = Column(Float)
    active_flows = Column(Integer)


def init_db():
    Base.metadata.create_all(bind=engine)
    # Databases created before alerts had reasons
    if "reasons" not in {c["name"] for c in inspect(engine).get_columns("alerts")}:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE alerts ADD COLUMN reasons VARCHAR"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
