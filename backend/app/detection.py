import os
from io import BytesIO
from pathlib import Path

import cv2
import numpy as np


RELEVANT_CLASSES = {
    "person": "pedestrian",
    "bicycle": "vehicle",
    "car": "vehicle",
    "motorcycle": "vehicle",
    "bus": "vehicle",
    "truck": "vehicle",
    "train": "train",
}


class ObjectDetector:
    def __init__(self):
        self.model = None
        self.model_name = os.getenv("YOLO_WEIGHTS", "").strip()
        self.confidence = float(os.getenv("DETECTION_CONFIDENCE", "0.35"))

    def load(self):
        if self.model is not None:
            return True
        if not self.model_name:
            return False
        weights = Path(self.model_name)
        if not weights.is_absolute():
            weights = Path(__file__).resolve().parents[2] / weights
        if not weights.exists():
            return False
        try:
            from ultralytics import YOLO
            self.model = YOLO(str(weights))
            return True
        except (ImportError, OSError, RuntimeError):
            return False

    def detect(self, image_bytes: bytes):
        if not self.load():
            return [], "no model weights configured", "Configure YOLO_WEIGHTS with a local pretrained .pt file."
        image = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError("Invalid image data")
        results = self.model.predict(image, conf=self.confidence, verbose=False)
        detections = []
        for result in results:
            names = result.names
            for box in result.boxes:
                class_id = int(box.cls[0])
                class_name = names.get(class_id, str(class_id))
                label = RELEVANT_CLASSES.get(class_name)
                if label is None:
                    continue
                x1, y1, x2, y2 = [round(float(value), 1) for value in box.xyxy[0].tolist()]
                detections.append({
                    "label": label,
                    "class_name": class_name,
                    "confidence": round(float(box.conf[0]), 4),
                    "box": [x1, y1, x2, y2],
                })
        return detections, "model inference completed", "Pretrained YOLO weights used for uploaded media."

    def detect_video(self, video_bytes: bytes, max_frames: int = 30):
        if not self.load():
            return [], "no model weights configured", "Configure YOLO_WEIGHTS with a local pretrained .pt file."
        temp_path = Path(__file__).resolve().parents[2] / "uploads" / "camera-upload.mp4"
        temp_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path.write_bytes(video_bytes)
        capture = cv2.VideoCapture(str(temp_path))
        detections = []
        frame_count = 0
        while frame_count < max_frames:
            success, frame = capture.read()
            if not success:
                break
            frame_count += 1
            if frame_count % 5:
                continue
            ok, encoded = cv2.imencode(".jpg", frame)
            if ok:
                found, _, _ = self.detect(encoded.tobytes())
                for detection in found:
                    detection["frame"] = frame_count
                    detections.append(detection)
        capture.release()
        return detections, "model inference completed", f"Analyzed first {frame_count} video frames."
