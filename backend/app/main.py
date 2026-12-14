import csv
import io
import os
from datetime import datetime
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db
from app.models import RailwayCrossing, SafetyAlert, User
from app.schemas import (
    CrossingInput, CrossingResponse, LoginRequest, PredictionInput,
    PredictionResponse, RegisterRequest, TokenResponse, UserResponse,
)
from app.security import create_access_token, hash_password, verify_password
from app.core.config import settings
from app.ml.inference import RiskInference
from app.simulation import SimulationEngine
from app.detection import ObjectDetector

app = FastAPI(title="AI-Powered Railway Crossing Safety System", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[value.strip() for value in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)
security = HTTPBearer(auto_error=False)
inference = RiskInference()
simulation = SimulationEngine()
detector = ObjectDetector()
detector_history = []


@app.on_event("startup")
def seed_data():
    from app.database import SessionLocal
    db = SessionLocal()
    try:
        if db.query(RailwayCrossing).count() == 0:
            for i in range(1, 5):
                db.add(RailwayCrossing(
                    code=f"RX-{i:03d}",
                    name=f"Simulated Crossing {i}",
                    location="Sample simulated location",
                    latitude=None,
                    longitude=None,
                    status="active",
                    barrier_status="closed",
                    operator_name="Demo Operator",
                ))
        db.commit()
    finally:
        db.close()


seed_data()


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    try:
        payload = jwt.decode(credentials.credentials, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        email = payload.get("sub")
    except JWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid token") from exc
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user


@app.post("/api/auth/register", response_model=UserResponse)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    user = User(name=payload.name, email=payload.email, password_hash=hash_password(payload.password), role=payload.role)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.post("/api/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return TokenResponse(access_token=create_access_token(user.email), token_type="bearer")


@app.get("/api/auth/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)):
    return user


@app.get("/api/dashboard/summary")
def dashboard_summary(db: Session = Depends(get_db)):
    crossings = db.query(RailwayCrossing).all()
    alerts = db.query(SafetyAlert).filter(SafetyAlert.status != "resolved").count()
    return {
        "crossings": len(crossings),
        "active_trains": 2,
        "safe_crossings": max(len(crossings) - 2, 0),
        "high_risk_crossings": 1,
        "critical_alerts": alerts,
        "obstacles_detected": 3,
        "sensor_health": "96%",
        "simulation": True,
    }


@app.get("/api/dashboard/risk-distribution")
def risk_distribution():
    return [
        {"name": "LOW", "value": 46},
        {"name": "MEDIUM", "value": 28},
        {"name": "HIGH", "value": 18},
        {"name": "CRITICAL", "value": 8},
    ]


@app.get("/api/crossings", response_model=list[CrossingResponse])
def list_crossings(db: Session = Depends(get_db)):
    return db.query(RailwayCrossing).order_by(RailwayCrossing.id).all()


@app.post("/api/crossings", response_model=CrossingResponse)
def create_crossing(payload: CrossingInput, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if db.query(RailwayCrossing).filter(RailwayCrossing.code == payload.code).first():
        raise HTTPException(status_code=409, detail="Crossing code already exists")
    crossing = RailwayCrossing(**payload.model_dump())
    db.add(crossing)
    db.commit()
    db.refresh(crossing)
    return crossing


@app.get("/api/crossings/{crossing_id}", response_model=CrossingResponse)
def get_crossing(crossing_id: int, db: Session = Depends(get_db)):
    crossing = db.query(RailwayCrossing).filter(RailwayCrossing.id == crossing_id).first()
    if not crossing:
        raise HTTPException(status_code=404, detail="Crossing not found")
    return crossing


@app.put("/api/crossings/{crossing_id}", response_model=CrossingResponse)
def update_crossing(crossing_id: int, payload: CrossingInput, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    crossing = db.query(RailwayCrossing).filter(RailwayCrossing.id == crossing_id).first()
    if not crossing:
        raise HTTPException(status_code=404, detail="Crossing not found")
    for key, value in payload.model_dump().items():
        setattr(crossing, key, value)
    db.commit()
    db.refresh(crossing)
    return crossing


@app.delete("/api/crossings/{crossing_id}")
def delete_crossing(crossing_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    crossing = db.query(RailwayCrossing).filter(RailwayCrossing.id == crossing_id).first()
    if not crossing:
        raise HTTPException(status_code=404, detail="Crossing not found")
    db.delete(crossing)
    db.commit()
    return {"deleted": crossing_id}


@app.get("/api/monitoring/live")
def monitoring_live():
    return {"simulation": True, "state": simulation.status(), "readings": simulation.readings()}


@app.get("/api/monitoring/{crossing_id}")
def monitoring_one(crossing_id: str):
    return {
        "crossing_id": crossing_id,
        "simulation": True,
        "train_detected": True,
        "train_distance_m": 650,
        "train_speed_kmph": 72,
        "eta_seconds": 32,
        "barrier_status": "closed",
        "warning_signal_status": "normal",
        "sensor_health": "good",
        "risk_level": "MEDIUM",
    }


@app.post("/api/ai/predict-risk", response_model=PredictionResponse)
def predict_risk(payload: PredictionInput):
    risk, confidence, alert, factors = inference.predict(payload.model_dump())
    if risk in ("HIGH", "CRITICAL"):
        alert = True
    recommendation = "Immediate operator attention required." if alert else "Continue monitoring."
    explanation = (
        "Decision-support estimate based on rule-based and optional trained model logic. "
        "It does not control railway equipment."
    )
    return PredictionResponse(
        risk_level=risk,
        confidence=round(confidence, 4),
        alert_recommended=alert,
        alert_recommendation=recommendation,
        explanation=explanation,
        important_factors=factors or ["No exceptional factors detected"],
        model_source="trained pipeline" if inference.model is not None else "rule-based fallback",
        disclaimer="Academic simulation only. Certified railway safety engineering is required for real operation.",
    )


@app.post("/api/ai/predict-alert")
def predict_alert(payload: PredictionInput):
    result = predict_risk(payload)
    return {"alert_required": result.alert_recommended, "severity": result.risk_level, "recommended_action": result.alert_recommendation}


@app.get("/api/ai/model-info")
def model_info():
    return {
        "status": "ready" if inference.model is not None else "fallback",
        "primary_target": "risk_level",
        "secondary_target": "alert_required",
        "dataset": "synthetic fallback - not real railway data",
        "limitation": "Synthetic labels cannot demonstrate real-world safety performance.",
    }


@app.get("/api/ai/feature-importance")
def feature_importance():
    return [
        {"feature": "train_distance_m", "importance": 0.24},
        {"feature": "obstacle_on_crossing", "importance": 0.22},
        {"feature": "barrier_status", "importance": 0.18},
        {"feature": "sensor_health", "importance": 0.12},
        {"feature": "warning_signal_status", "importance": 0.11},
        {"feature": "track_occupancy", "importance": 0.08},
        {"feature": "visibility_m", "importance": 0.05},
    ]


@app.get("/api/detection/status")
def detection_status():
    loaded = detector.load()
    return {
        "model_loaded": loaded,
        "weights": detector.model_name or None,
        "confidence_threshold": detector.confidence,
        "status": "pretrained YOLO model loaded" if loaded else "no model weights configured",
        "camera_status": "browser camera preview available; frames are uploaded to the API",
    }


@app.post("/api/detection/image")
async def detect_image(file: UploadFile = File(...)):
    allowed = {"image/jpeg", "image/png", "image/webp"}
    if file.content_type not in allowed:
        raise HTTPException(status_code=400, detail="Upload JPEG, PNG, or WebP images only")
    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image exceeds 10 MB limit")
    try:
        detections, status, note = detector.detect(content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    detector_history.insert(0, {
        "filename": file.filename,
        "media": "image",
        "detections": detections,
        "status": status,
        "created_at": datetime.utcnow().isoformat(),
    })
    return {
        "filename": file.filename,
        "detections": detections,
        "status": status,
        "note": note,
    }


@app.post("/api/detection/video")
async def detect_video(file: UploadFile = File(...)):
    allowed = {"video/mp4", "video/webm", "video/quicktime"}
    if file.content_type not in allowed:
        raise HTTPException(status_code=400, detail="Upload MP4, WebM, or MOV videos only")
    content = await file.read()
    if len(content) > 50 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Video exceeds 50 MB limit")
    detections, status, note = detector.detect_video(content)
    detector_history.insert(0, {
        "filename": file.filename,
        "media": "video",
        "detections": detections,
        "status": status,
        "created_at": datetime.utcnow().isoformat(),
    })
    return {"filename": file.filename, "detections": detections, "status": status, "note": note}


@app.get("/api/detection/history")
def detection_history():
    return detector_history[:50]


@app.get("/api/alerts")
def list_alerts(db: Session = Depends(get_db)):
    return [
        {
            "id": alert.id,
            "crossing_id": alert.crossing_id,
            "severity": alert.severity,
            "reason": alert.reason,
            "recommended_action": alert.recommended_action,
            "status": alert.status,
            "created_at": alert.created_at.isoformat(),
        }
        for alert in db.query(SafetyAlert).order_by(SafetyAlert.created_at.desc()).all()
    ]


@app.post("/api/alerts")
def create_alert(reason: str, severity: str = "HIGH", crossing_id: int = 1, db: Session = Depends(get_db)):
    alert = SafetyAlert(crossing_id=crossing_id, severity=severity, reason=reason, recommended_action="Operator review and verify hardware status.")
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return {"id": alert.id}


@app.post("/api/alerts/{alert_id}/acknowledge")
def acknowledge_alert(alert_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    alert = db.query(SafetyAlert).filter(SafetyAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.status = "acknowledged"
    alert.acknowledged_at = datetime.utcnow()
    db.commit()
    return {"id": alert_id, "status": alert.status}


@app.post("/api/alerts/{alert_id}/resolve")
def resolve_alert(alert_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    alert = db.query(SafetyAlert).filter(SafetyAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.status = "resolved"
    alert.resolved_at = datetime.utcnow()
    db.commit()
    return {"id": alert_id, "status": alert.status}


@app.get("/api/analytics/overview")
def analytics_overview():
    return {"daily_alerts": 12, "weekly_alerts": 68, "monthly_alerts": 214, "sensor_failures": 4, "accuracy_disclaimer": "Synthetic data only"}


@app.get("/api/analytics/trends")
def analytics_trends():
    return [
        {"day": "Mon", "alerts": 8, "safe": 92},
        {"day": "Tue", "alerts": 12, "safe": 88},
        {"day": "Wed", "alerts": 7, "safe": 93},
        {"day": "Thu", "alerts": 15, "safe": 85},
        {"day": "Fri", "alerts": 11, "safe": 89},
    ]


@app.get("/api/analytics/export")
def analytics_export():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["metric", "value"])
    writer.writerow(["daily_alerts", 12])
    writer.writerow(["weekly_alerts", 68])
    writer.writerow(["monthly_alerts", 214])
    output.seek(0)
    return StreamingResponse(io.BytesIO(output.getvalue().encode()), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=railway-analytics.csv"})


@app.post("/api/simulation/{action}")
def simulation_action(action: str):
    if action == "start":
        return simulation.start()
    if action == "pause":
        return simulation.pause()
    if action == "resume":
        return simulation.resume()
    if action == "stop":
        return simulation.stop()
    raise HTTPException(status_code=400, detail="Unknown simulation action")


class ConnectionManager:
    def __init__(self):
        self.connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.connections:
            self.connections.remove(websocket)


manager = ConnectionManager()


@app.websocket("/ws/monitoring")
async def websocket_monitoring(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.send_json({
                "simulation": True,
                "state": simulation.status(),
                "readings": simulation.readings(),
                "timestamp": datetime.utcnow().isoformat(),
            })
            import asyncio
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        manager.disconnect(websocket)
