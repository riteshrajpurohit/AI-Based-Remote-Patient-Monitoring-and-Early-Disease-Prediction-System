"""
Health measurements & longitudinal ingestion routes for PT028.
"""

from typing import List, Optional
from datetime import datetime
import io
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import HealthMeasurement, Patient, User
from backend.schemas import MeasurementCreate, MeasurementResponse
from backend.auth import get_current_user

router = APIRouter(prefix="/measurements", tags=["Health Measurements"])


@router.post("", response_model=MeasurementResponse, status_code=status.HTTP_201_CREATED)
def record_measurement(
    measurement_in: MeasurementCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    patient = db.query(Patient).filter(Patient.id == measurement_in.patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    m = HealthMeasurement(
        patient_id=measurement_in.patient_id,
        timestamp=measurement_in.timestamp or datetime.utcnow(),
        heart_rate=measurement_in.heart_rate,
        systolic_bp=measurement_in.systolic_bp,
        diastolic_bp=measurement_in.diastolic_bp,
        glucose=measurement_in.glucose,
        spo2=measurement_in.spo2,
        temperature=measurement_in.temperature,
        weight=measurement_in.weight or patient.weight
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    return m


@router.get("/{patient_id}", response_model=List[MeasurementResponse])
def get_measurements(
    patient_id: int,
    limit: int = 180,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    measurements = (
        db.query(HealthMeasurement)
        .filter(HealthMeasurement.patient_id == patient_id)
        .order_by(HealthMeasurement.timestamp.asc())
        .limit(limit)
        .all()
    )
    return measurements


@router.post("/upload-csv/{patient_id}", status_code=status.HTTP_201_CREATED)
async def upload_csv_measurements(
    patient_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    contents = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(contents))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse CSV file: {str(e)}")

    # Column mapping tolerance
    col_map = {
        "heart_rate": ["heart_rate", "hr", "HeartRate"],
        "systolic_bp": ["systolic_bp", "sbp", "ap_hi", "SystolicBP"],
        "diastolic_bp": ["diastolic_bp", "dbp", "ap_lo", "DiastolicBP"],
        "glucose": ["glucose", "gluc", "BloodGlucose", "Glucose"],
        "spo2": ["spo2", "SpO2", "oxygen"],
        "temperature": ["temperature", "temp"],
        "weight": ["weight", "Weight"]
    }

    resolved_cols = {}
    for standard_name, candidates in col_map.items():
        for c in candidates:
            if c in df.columns:
                resolved_cols[standard_name] = c
                break

    records_created = 0
    now = datetime.utcnow()

    for idx, row in df.iterrows():
        # Determine timestamp
        if "timestamp" in df.columns and pd.notnull(row["timestamp"]):
            try:
                ts = pd.to_datetime(row["timestamp"]).to_pydatetime()
            except Exception:
                ts = now
        elif "day" in df.columns and pd.notnull(row["day"]):
            # Convert day offset from 180 days ago
            days_ago = max(0, 180 - int(row["day"]))
            ts = pd.Timestamp.now() - pd.Timedelta(days=days_ago)
            ts = ts.to_pydatetime()
        else:
            ts = now

        def get_val(key):
            actual_col = resolved_cols.get(key)
            if actual_col and pd.notnull(row[actual_col]):
                return float(row[actual_col])
            return None

        m = HealthMeasurement(
            patient_id=patient_id,
            timestamp=ts,
            heart_rate=get_val("heart_rate"),
            systolic_bp=get_val("systolic_bp"),
            diastolic_bp=get_val("diastolic_bp"),
            glucose=get_val("glucose"),
            spo2=get_val("spo2"),
            temperature=get_val("temperature"),
            weight=get_val("weight") or patient.weight
        )
        db.add(m)
        records_created += 1

    db.commit()
    return {
        "message": f"Successfully ingested {records_created} measurements for patient #{patient_id}",
        "records_count": records_created
    }
