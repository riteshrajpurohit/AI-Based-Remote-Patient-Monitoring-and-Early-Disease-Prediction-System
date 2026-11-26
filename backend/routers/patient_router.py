"""
Patient management routes for PT028.
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Patient, User, HealthMeasurement, Alert
from backend.schemas import PatientCreate, PatientResponse
from backend.auth import get_current_user

router = APIRouter(prefix="/patients", tags=["Patients"])


def build_patient_response(patient: Patient, db: Session) -> PatientResponse:
    bmi = round(patient.weight / ((patient.height / 100.0) ** 2), 2)
    latest_m = (
        db.query(HealthMeasurement)
        .filter(HealthMeasurement.patient_id == patient.id)
        .order_by(HealthMeasurement.timestamp.desc())
        .first()
    )
    latest_vitals = None
    if latest_m:
        latest_vitals = {
            "timestamp": latest_m.timestamp.isoformat(),
            "heart_rate": latest_m.heart_rate,
            "systolic_bp": latest_m.systolic_bp,
            "diastolic_bp": latest_m.diastolic_bp,
            "glucose": latest_m.glucose,
            "spo2": latest_m.spo2,
            "temperature": latest_m.temperature,
            "weight": latest_m.weight
        }

    active_alerts = (
        db.query(Alert)
        .filter(Alert.patient_id == patient.id, Alert.status == "ACTIVE")
        .count()
    )

    return PatientResponse(
        id=patient.id,
        user_id=patient.user_id,
        name=patient.user.name if patient.user else f"Patient #{patient.id}",
        email=patient.user.email if patient.user else "",
        age=patient.age,
        gender=patient.gender,
        height=patient.height,
        weight=patient.weight,
        medical_history=patient.medical_history,
        bmi=bmi,
        created_at=patient.created_at,
        latest_vitals=latest_vitals,
        active_alerts_count=active_alerts
    )


@router.get("", response_model=List[PatientResponse])
def get_all_patients(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns list of patients.
    Doctors see all patients; patients see only their own record.
    """
    if current_user.role == "doctor":
        patients = db.query(Patient).all()
    else:
        if not current_user.patient:
            return []
        patients = [current_user.patient]

    return [build_patient_response(p, db) for p in patients]


@router.post("", response_model=PatientResponse, status_code=status.HTTP_201_CREATED)
def create_patient(
    patient_in: PatientCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    target_user = db.query(User).filter(User.id == patient_in.user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="Target user not found")

    existing = db.query(Patient).filter(Patient.user_id == patient_in.user_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Patient profile already exists for this user")

    patient = Patient(
        user_id=patient_in.user_id,
        age=patient_in.age,
        gender=patient_in.gender,
        height=patient_in.height,
        weight=patient_in.weight,
        medical_history=patient_in.medical_history
    )
    db.add(patient)
    db.commit()
    db.refresh(patient)
    return build_patient_response(patient, db)


@router.get("/{id}", response_model=PatientResponse)
def get_patient_by_id(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    patient = db.query(Patient).filter(Patient.id == id).first()
    if not patient:
        raise HTTPException(status_code=404, detail=f"Patient {id} not found")

    # Access check: doctor or the patient themselves
    if current_user.role != "doctor" and current_user.id != patient.user_id:
        raise HTTPException(status_code=403, detail="Not authorized to access this patient record")

    return build_patient_response(patient, db)
