"""
Longitudinal Patient Monitoring Simulator for PT028.
Provides an interactive simulation engine to demonstrate progressive clinical deterioration in real-time.
"""

from datetime import datetime, timedelta
import random
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Patient, HealthMeasurement, User
from backend.auth import get_current_user
from backend.routers.prediction_router import execute_disease_prediction
from backend.engines import compute_risk_trajectory

router = APIRouter(prefix="/simulate", tags=["Patient Monitoring Simulator"])


@router.post("/{patient_id}/next-day", status_code=status.HTTP_201_CREATED)
def simulate_next_day(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Simulates the passage of 1 monitoring day by generating a progressive step of deteriorating vitals,
    persisting the new measurement, re-running all 4 disease models, re-evaluating SHAP contributions,
    updating the patient's Risk Trajectory, and generating smart alerts.
    """
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    # Fetch latest measurement
    latest_m = (
        db.query(HealthMeasurement)
        .filter(HealthMeasurement.patient_id == patient_id)
        .order_by(HealthMeasurement.timestamp.desc())
        .first()
    )

    if latest_m:
        next_ts = latest_m.timestamp + timedelta(days=1)
        # Apply clinical deterioration drifts
        new_hr = round(float(latest_m.heart_rate or 75.0) + random.uniform(1.8, 3.8), 1)
        new_sbp = round(float(latest_m.systolic_bp or 122.0) + random.uniform(2.5, 5.0), 1)
        new_dbp = round(float(latest_m.diastolic_bp or 80.0) + random.uniform(1.2, 3.0), 1)
        new_gluc = round(float(latest_m.glucose or 105.0) + random.uniform(3.5, 7.5), 1)
        new_spo2 = round(max(88.0, float(latest_m.spo2 or 98.0) - random.uniform(0.15, 0.45)), 1)
        new_weight = round(float(latest_m.weight or patient.weight) + random.uniform(0.05, 0.20), 1)
        new_temp = round(float(latest_m.temperature or 36.6) + random.uniform(-0.1, 0.2), 1)
    else:
        next_ts = datetime.utcnow()
        new_hr = 74.0
        new_sbp = 126.0
        new_dbp = 82.0
        new_gluc = 108.0
        new_spo2 = 98.2
        new_weight = patient.weight
        new_temp = 36.6

    new_measurement = HealthMeasurement(
        patient_id=patient_id,
        timestamp=next_ts,
        heart_rate=new_hr,
        systolic_bp=new_sbp,
        diastolic_bp=new_dbp,
        glucose=new_gluc,
        spo2=new_spo2,
        temperature=new_temp,
        weight=new_weight
    )
    db.add(new_measurement)
    db.commit()
    db.refresh(new_measurement)

    # Re-run all 4 disease models
    diseases = ["cardiovascular", "diabetes", "kidney", "liver"]
    prediction_results = {}
    for d in diseases:
        pred_res = execute_disease_prediction(d, patient_id, None, db)
        prediction_results[d] = {
            "risk_probability": pred_res["risk_probability"],
            "risk_level": pred_res["risk_level"],
            "patient_explanation": pred_res["patient_explanation"],
            "top_features": pred_res["explanations"],
            "alert": pred_res["alert"]
        }

    # Fetch updated predictions to compute updated trajectory
    from backend.models import Prediction
    all_preds = (
        db.query(Prediction)
        .filter(Prediction.patient_id == patient_id)
        .order_by(Prediction.timestamp.asc())
        .all()
    )
    p_dicts = [
        {
            "disease": p.disease,
            "risk_probability": p.risk_probability,
            "risk_level": p.risk_level,
            "timestamp": p.timestamp
        }
        for p in all_preds
    ]
    trajectory_info = compute_risk_trajectory(p_dicts)

    return {
        "status": "success",
        "patient_id": patient_id,
        "simulated_day_timestamp": next_ts.isoformat(),
        "injected_vitals": {
            "heart_rate": new_hr,
            "systolic_bp": new_sbp,
            "diastolic_bp": new_dbp,
            "glucose": new_gluc,
            "spo2": new_spo2,
            "temperature": new_temp,
            "weight": new_weight
        },
        "predictions": prediction_results,
        "risk_trajectory": trajectory_info["trajectory"],
        "overall_monitoring_status": trajectory_info["overall_monitoring_status"]
    }
