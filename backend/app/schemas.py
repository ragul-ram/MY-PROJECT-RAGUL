from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: Literal["admin", "operator"] = "operator"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str
    role: str


class CrossingInput(BaseModel):
    code: str = Field(min_length=2, max_length=50)
    name: str = Field(min_length=2, max_length=150)
    location: str = Field(min_length=2, max_length=200)
    latitude: float | None = None
    longitude: float | None = None
    status: str = "active"
    barrier_status: str = "closed"
    operator_name: str | None = None


class CrossingResponse(CrossingInput):
    model_config = ConfigDict(from_attributes=True)
    id: int


class PredictionInput(BaseModel):
    train_detected: bool = True
    train_distance_m: float = Field(ge=0)
    train_speed_kmph: float = Field(ge=0)
    vehicle_detected: bool = False
    pedestrian_detected: bool = False
    other_obstacle_detected: bool = False
    obstacle_on_crossing: bool = False
    barrier_status: Literal["open", "closed", "fault"] = "closed"
    warning_signal_status: Literal["normal", "malfunction", "off"] = "normal"
    weather: Literal["clear", "fog", "rain", "storm"] = "clear"
    visibility_m: float = Field(ge=0)
    track_occupancy: Literal["clear", "occupied", "uncertain"] = "clear"
    sensor_health: Literal["good", "degraded", "failed"] = "good"


class PredictionResponse(BaseModel):
    risk_level: str
    confidence: float
    alert_recommended: bool
    alert_recommendation: str
    explanation: str
    important_factors: list[str]
    model_source: str
    disclaimer: str
