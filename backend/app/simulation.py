import asyncio
import random
from enum import Enum


class SimulationState(str, Enum):
    STOPPED = "stopped"
    RUNNING = "running"
    PAUSED = "paused"


class SimulationEngine:
    def __init__(self):
        self.state = SimulationState.STOPPED
        self.tick = 0

    def start(self):
        self.state = SimulationState.RUNNING
        self.tick = 0
        return self.status()

    def pause(self):
        self.state = SimulationState.PAUSED
        return self.status()

    def resume(self):
        if self.state != SimulationState.STOPPED:
            self.state = SimulationState.RUNNING
        return self.status()

    def stop(self):
        self.state = SimulationState.STOPPED
        return self.status()

    def status(self):
        return {"state": self.state.value, "tick": self.tick, "label": "SIMULATION - NOT LIVE TELEMETRY"}

    def readings(self):
        self.tick += 1
        if self.state != SimulationState.RUNNING:
            return []
        readings = []
        for index in range(1, 5):
            distance = max(20, 1200 - (self.tick * 37 * index) % 1180)
            obstacle = random.random() < 0.18
            speed = random.randint(30, 110)
            readings.append({
                "crossing_id": f"RX-{index:03d}",
                "train_detected": distance < 1000,
                "train_distance_m": round(distance, 1),
                "train_speed_kmph": speed,
                "eta_seconds": round(distance / max(speed / 3.6, 1), 1),
                "vehicle_detected": random.random() < 0.35,
                "pedestrian_detected": random.random() < 0.12,
                "obstacle_detected": obstacle,
                "barrier_status": "closed" if random.random() > 0.08 else "open",
                "warning_signal_status": "normal" if random.random() > 0.06 else "malfunction",
                "weather": random.choice(["clear", "clear", "rain", "fog"]),
                "visibility_m": random.choice([1200, 900, 500, 120]),
                "track_occupancy": random.choice(["clear", "clear", "occupied", "uncertain"]),
                "sensor_health": random.choice(["good", "good", "good", "degraded"]),
                "simulation": True,
            })
        return readings
