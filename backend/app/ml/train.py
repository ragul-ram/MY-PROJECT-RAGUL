from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GridSearchCV, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


FEATURES = [
    "train_detected", "train_distance_m", "train_speed_kmph",
    "vehicle_detected", "pedestrian_detected", "other_obstacle_detected",
    "obstacle_on_crossing", "barrier_status", "warning_signal_status",
    "weather", "visibility_m", "track_occupancy", "sensor_health",
]


def generate_synthetic_dataset(path: Path, rows: int = 3000):
    rng = np.random.default_rng(42)
    distance = rng.uniform(20, 1500, rows)
    speed = rng.uniform(5, 120, rows)
    vehicle = rng.random(rows) < 0.35
    pedestrian = rng.random(rows) < 0.15
    obstacle = rng.random(rows) < 0.20
    barrier = rng.choice(["open", "closed", "fault"], rows, p=[0.12, 0.84, 0.04])
    warning = rng.choice(["normal", "malfunction", "off"], rows, p=[0.88, 0.08, 0.04])
    weather = rng.choice(["clear", "fog", "rain", "storm"], rows, p=[0.65, 0.12, 0.17, 0.06])
    visibility = rng.uniform(50, 2000, rows)
    track = rng.choice(["clear", "occupied", "uncertain"], rows, p=[0.82, 0.14, 0.04])
    sensor = rng.choice(["good", "degraded", "failed"], rows, p=[0.88, 0.09, 0.03])
    train_detected = distance < 1000
    data = []
    for i in range(rows):
        score = 0
        if train_detected[i] and distance[i] < 300:
            score += 3
        if obstacle[i]:
            score += 3
        if barrier[i] != "closed":
            score += 3
        if warning[i] != "normal":
            score += 2
        if sensor[i] != "good":
            score += 2
        if track[i] != "clear":
            score += 2
        if visibility[i] < 150:
            score += 1
        risk = "CRITICAL" if score >= 8 else "HIGH" if score >= 5 else "MEDIUM" if score >= 2 else "LOW"
        data.append({
            "timestamp": pd.Timestamp("2026-01-01") + pd.to_timedelta(i, unit="m"),
            "crossing_id": f"RX-{rng.integers(1, 5):03d}",
            "train_detected": bool(train_detected[i]),
            "train_distance_m": round(distance[i], 1),
            "train_speed_kmph": round(speed[i], 1),
            "time_to_train_sec": round(distance[i] / max(speed[i] / 3.6, 1), 1),
            "vehicle_detected": bool(vehicle[i]),
            "pedestrian_detected": bool(pedestrian[i]),
            "other_obstacle_detected": bool(obstacle[i]),
            "obstacle_on_crossing": bool(obstacle[i]),
            "barrier_status": barrier[i],
            "warning_signal_status": warning[i],
            "weather": weather[i],
            "visibility_m": round(visibility[i], 1),
            "track_occupancy": track[i],
            "sensor_health": sensor[i],
            "risk_level": risk,
            "alert_required": score >= 5,
        })
    frame = pd.DataFrame(data)
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False)
    return frame


def train(dataset_path: Path, model_dir: Path):
    frame = pd.read_csv(dataset_path)
    train_frame = frame[FEATURES]
    target = frame["risk_level"]

    numeric = [
        "train_distance_m", "train_speed_kmph", "visibility_m",
    ]
    categorical = [column for column in FEATURES if column not in numeric]
    numeric_transform = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scale", StandardScaler()),
    ])
    categorical_transform = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encode", OneHotEncoder(handle_unknown="ignore")),
    ])
    preprocessing = ColumnTransformer([
        ("numeric", numeric_transform, numeric),
        ("categorical", categorical_transform, categorical),
    ])
    model = Pipeline([
        ("preprocess", preprocessing),
        ("classifier", GradientBoostingClassifier(random_state=42)),
    ])
    grid = GridSearchCV(model, {"classifier__n_estimators": [50, 100], "classifier__max_depth": [2, 3]}, cv=3)
    x_train, x_test, y_train, y_test = train_test_split(
        train_frame, target, test_size=0.25, random_state=42, stratify=target
    )
    grid.fit(x_train, y_train)
    model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(grid.best_estimator_, model_dir / "risk_pipeline.joblib")
    joblib.dump(grid.cv_results_, model_dir / "training_metadata.joblib")
    return {
        "best_params": grid.best_params_,
        "test_accuracy": float(grid.score(x_test, y_test)),
        "rows": len(frame),
        "model": str(model_dir / "risk_pipeline.joblib"),
    }


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[3]
    dataset = root / "dataset" / "railway_crossing_safety_synthetic_dataset.csv"
    frame = generate_synthetic_dataset(dataset)
    print(train(dataset, root / "models"))
