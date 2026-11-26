"""
Pydantic schemas for PT028 healthcare API.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


# ===================== USER & AUTH =====================
class UserBase(BaseModel):
    name: str
    email: EmailStr
    role: str = Field(default="patient", description="'patient' or 'doctor'")


class UserRegister(UserBase):
    password: str
    # Optional patient profile fields if role == 'patient'
    age: Optional[int] = None
    gender: Optional[str] = None
    height: Optional[float] = None
    weight: Optional[float] = None
    medical_history: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(UserBase):
    id: int
    patient_id: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# ===================== PATIENTS =====================
class PatientBase(BaseModel):
    age: int
    gender: str
    height: float
    weight: float
    medical_history: Optional[str] = None


class PatientCreate(PatientBase):
    user_id: int


class PatientResponse(PatientBase):
    id: int
    user_id: int
    name: str
    email: str
    bmi: float
    created_at: datetime
    latest_vitals: Optional[Dict[str, Any]] = None
    active_alerts_count: int = 0

    class Config:
        from_attributes = True


# ===================== HEALTH MEASUREMENTS =====================
class MeasurementCreate(BaseModel):
    patient_id: int
    timestamp: Optional[datetime] = None
    heart_rate: Optional[float] = None
    systolic_bp: Optional[float] = None
    diastolic_bp: Optional[float] = None
    glucose: Optional[float] = None
    spo2: Optional[float] = None
    temperature: Optional[float] = None
    weight: Optional[float] = None


class MeasurementResponse(BaseModel):
    id: int
    patient_id: int
    timestamp: datetime
    heart_rate: Optional[float] = None
    systolic_bp: Optional[float] = None
    diastolic_bp: Optional[float] = None
    glucose: Optional[float] = None
    spo2: Optional[float] = None
    temperature: Optional[float] = None
    weight: Optional[float] = None

    class Config:
        from_attributes = True


# ===================== PREDICTIONS & EXPLANATIONS =====================
class ExplanationResponse(BaseModel):
    feature: str
    impact: float
    direction: str

    class Config:
        from_attributes = True


class PredictionRequest(BaseModel):
    patient_id: int
    custom_features: Optional[Dict[str, Any]] = None


class PredictionResponse(BaseModel):
    id: int
    patient_id: int
    timestamp: datetime
    disease: str
    risk_probability: float
    risk_level: str
    model_version: str
    explanations: List[ExplanationResponse]
    patient_explanation: Optional[str] = None
    alert: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True


class MultiDiseasePredictionResponse(BaseModel):
    patient_id: int
    timestamp: datetime
    predictions: Dict[str, Dict[str, Any]]
    risk_trajectory: str
    overall_monitoring_status: str
    active_alerts: List[Dict[str, Any]]


# ===================== ALERTS =====================
class AlertResponse(BaseModel):
    id: int
    patient_id: int
    disease: str
    severity: str
    message: str
    timestamp: datetime
    status: str

    class Config:
        from_attributes = True


# ===================== TRENDS & LONGITUDINAL =====================
class TrendResponse(BaseModel):
    patient_id: int
    baseline: Dict[str, Any]
    trends: Dict[str, Any]
    risk_trajectory: str
    overall_monitoring_status: str
    vitals_history: List[Dict[str, Any]]
