# AI-Powered Smart Railway Crossing Safety and Early Warning System

Academic decision-support application for simulated railway crossing monitoring.

> **Safety limitation:** This project is an academic simulation. It must never be used to operate real railway barriers or signals. Real deployment requires certified railway safety engineering, validated hardware, fail-safe control, and regulatory approval.

## Features

- React 19/Vite command-center dashboard
- FastAPI REST API and WebSocket monitoring
- SQLite local database (PostgreSQL supported by Docker Compose)
- JWT authentication and role fields
- Rule-based risk evaluation with optional trained ML pipeline
- Start/pause/resume/stop simulated monitoring
- Uploaded-image/video detection endpoints
- Alert management and CSV export
- Crossing management and analytics
- Docker deployment

## Dataset and model limitation

The supplied dataset was not present in the initial workspace. `backend/app/ml/train.py` creates an explicitly synthetic fallback CSV and trains a Gradient Boosting pipeline. Synthetic labels do not prove real-world performance. The source file is:

`dataset/railway_crossing_safety_synthetic_dataset.csv`

## Local setup

### Backend

```powershell
cd "d:\Ai Smart Railway Cross detection\railway-safety-system\backend"
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:DATABASE_URL="sqlite:///./railway.db"
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The API runs at `http://127.0.0.1:8000`; Swagger is at `/docs`.

### Train the model

```powershell
cd "d:\Ai Smart Railway Cross detection\railway-safety-system\backend"
python app/ml/train.py
```

Restart the backend after training.

### Frontend

```powershell
cd "d:\Ai Smart Railway Cross detection\railway-safety-system\frontend"
npm.cmd install
npm.cmd run dev
```

Open `http://localhost:5173`.

## Docker

```powershell
cd "d:\Ai Smart Railway Cross detection\railway-safety-system"
docker compose up --build
```

Frontend: `http://localhost:5173`
API: `http://localhost:8000`

## Tests

```powershell
cd "d:\Ai Smart Railway Cross detection\railway-safety-system\backend"
pytest -q
```

```powershell
cd "d:\Ai Smart Railway Cross detection\railway-safety-system\frontend"
npm.cmd run build
npm.cmd test
```

## API groups

Authentication, crossings, monitoring, AI prediction, detection, alerts, analytics, simulation, and WebSocket monitoring are implemented. Map coordinates are intentionally absent and all map locations are marked as simulated.

## Limitations

- Set `YOLO_WEIGHTS` to a local pretrained YOLO `.pt` file and restart the backend to enable object inference. The weights directory is mounted read-only by Docker Compose; no weights are downloaded or inferred automatically.
- The browser camera preview uses `navigator.mediaDevices.getUserMedia`. It requires browser camera permission and typically HTTPS or localhost. Captured frames are uploaded as media analysis, not live certified railway telemetry.
- PostgreSQL support requires the `psycopg`/`psycopg2` driver not included for local SQLite use.
- Browser notifications are not enabled until permission is obtained.
- PDF export can be added by an export library; CSV export is implemented.
