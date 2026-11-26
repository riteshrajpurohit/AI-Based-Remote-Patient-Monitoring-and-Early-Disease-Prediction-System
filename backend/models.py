"""
SQLAlchemy ORM models for PT028 healthcare database.
"""

from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    Float,
    String,
    Text,
    DateTime,
    ForeignKey
)
from sqlalchemy.orm import relationship
from backend.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="patient")  # 'patient' | 'doctor'
    created_at = Column(DateTime, default=datetime.utcnow)

    patient = relationship("Patient", back_populates="user", uselist=False, cascade="all, delete-orphan")


class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    age = Column(Integer, nullable=False)
    gender = Column(String(20), nullable=False)  # 'Male', 'Female', 'Other'
    height = Column(Float, nullable=False)  # in cm
    weight = Column(Float, nullable=False)  # in kg
    medical_history = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="patient")
    measurements = relationship("HealthMeasurement", back_populates="patient", cascade="all, delete-orphan", order_by="HealthMeasurement.timestamp.asc()")
    predictions = relationship("Prediction", back_populates="patient", cascade="all, delete-orphan", order_by="Prediction.timestamp.asc()")
    alerts = relationship("Alert", back_populates="patient", cascade="all, delete-orphan", order_by="Alert.timestamp.desc()")


class HealthMeasurement(Base):
    __tablename__ = "health_measurements"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    heart_rate = Column(Float, nullable=True)      # bpm
    systolic_bp = Column(Float, nullable=True)     # mmHg
    diastolic_bp = Column(Float, nullable=True)    # mmHg
    glucose = Column(Float, nullable=True)         # mg/dL
    spo2 = Column(Float, nullable=True)            # %
    temperature = Column(Float, nullable=True)     # Celsius
    weight = Column(Float, nullable=True)          # kg

    patient = relationship("Patient", back_populates="measurements")


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    disease = Column(String(50), nullable=False)  # 'cardiovascular', 'diabetes', 'kidney', 'liver'
    risk_probability = Column(Float, nullable=False)  # 0.0 to 100.0%
    risk_level = Column(String(20), nullable=False)   # 'LOW', 'MEDIUM', 'HIGH'
    model_version = Column(String(20), default="1.0.0")

    patient = relationship("Patient", back_populates="predictions")
    explanations = relationship("Explanation", back_populates="prediction", cascade="all, delete-orphan")


class Explanation(Base):
    __tablename__ = "explanations"

    id = Column(Integer, primary_key=True, index=True)
    prediction_id = Column(Integer, ForeignKey("predictions.id"), nullable=False, index=True)
    feature = Column(String(100), nullable=False)
    impact = Column(Float, nullable=False)  # absolute magnitude
    direction = Column(String(50), nullable=False)  # 'increases risk' | 'decreases risk'

    prediction = relationship("Prediction", back_populates="explanations")


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False, index=True)
    disease = Column(String(50), nullable=False)
    severity = Column(String(20), nullable=False)  # 'GREEN', 'AMBER', 'RED'
    message = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    status = Column(String(20), default="ACTIVE")  # 'ACTIVE', 'ACKNOWLEDGED'

    patient = relationship("Patient", back_populates="alerts")
