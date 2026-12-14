from pathlib import Path
import sys

import joblib
import pandas as pd
import sklearn._loss
import sklearn.compose._column_transformer


FEATURES = [
    "train_detected", "train_distance_m", "train_speed_kmph",
    "vehicle_detected", "pedestrian_detected", "other_obstacle_detected",
    "obstacle_on_crossing", "barrier_status", "warning_signal_status",
    "weather", "visibility_m", "track_occupancy", "sensor_health",
]


class RiskInference:
    def __init__(self):
        self.model = None
        if not hasattr(sklearn.compose._column_transformer, "_RemainderColsList"):
            class _RemainderColsList(list):
                pass
            sklearn.compose._column_transformer._RemainderColsList = _RemainderColsList

        sys.modules.setdefault("_loss", sklearn._loss)
        if hasattr(sklearn._loss, "_loss"):
            sys.modules.setdefault("_loss._loss", sklearn._loss._loss)

        model_path = Path(__file__).resolve().parents[3] / "models" / "risk_pipeline.joblib"
        if model_path.exists():
            self.model = joblib.load(model_path)

    def predict(self, payload: dict):
        if self.model is None:
            return self.rule_fallback(payload)
        frame = pd.DataFrame([{key: payload[key] for key in FEATURES}])
        risk = str(self.model.predict(frame)[0])
        probabilities = getattr(self.model, "predict_proba", None)
        confidence = 0.75
        if probabilities:
            confidence = float(max(probabilities(frame)[0]))
        _, _, alert, factors = self.rule_fallback(payload)
        return risk, confidence, alert, factors

    @staticmethod
    def rule_fallback(payload: dict):
        factors = []
        score = 0
        distance = payload["train_distance_m"]
        obstacle = payload["obstacle_on_crossing"] or payload["other_obstacle_detected"]
        if payload["train_detected"] and distance < 300:
            score += 3
            factors.append("Train is within 300 m")
        if obstacle:
            score += 3
            factors.append("Obstacle detected on or near the crossing")
        if payload["barrier_status"] != "closed":
            score += 3
            factors.append("Barrier is not confirmed closed")
        if payload["warning_signal_status"] != "normal":
            score += 2
            factors.append("Warning signal malfunction")
        if payload["sensor_health"] != "good":
            score += 2
            factors.append("Sensor health is degraded or failed")
        if payload["track_occupancy"] != "clear":
            score += 2
            factors.append("Track occupancy is uncertain")
        if payload["visibility_m"] < 150:
            score += 1
            factors.append("Low visibility")
        risk = "CRITICAL" if score >= 8 else "HIGH" if score >= 5 else "MEDIUM" if score >= 2 else "LOW"
        return risk, 0.82 if score else 0.72, score >= 5, factors