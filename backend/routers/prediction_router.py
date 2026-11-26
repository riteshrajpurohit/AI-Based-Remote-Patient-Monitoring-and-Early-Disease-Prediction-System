"""
Prediction, Explainability, and Longitudinal Trend routes for PT028.
"""

import os
import sys
from typing import List, Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from backend.database import get_db
from backend.models import Patient, HealthMeasurement, Prediction, Explanation, Alert, User
from backend.schemas import (
    PredictionRequest,
    PredictionResponse,
    MultiDiseasePredictionResponse,
    TrendResponse,
    ExplanationResponse
)
from backend.auth import get_current_user
from backend.engines import (
    compute_personal_baseline,
    compute_vitals_trends,
    compute_risk_trajectory,
    evaluate_clinical_alert,
    format_xai_output
)
from predict import predict as run_ml_prediction

router = APIRouter(tags=["Predictions & Clinical Intelligence"])


def build_patient_disease_features(
    disease: str,
    patient: Patient,
    latest_m: Optional[HealthMeasurement] = None,
    custom_overrides: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Constructs model-compatible feature dictionaries from patient telemetry & profile."""
    h = patient.height or 170.0
    w = (latest_m.weight if latest_m and latest_m.weight else patient.weight) or 70.0
    bmi = round(w / ((h / 100.0) ** 2), 2)
    med_hist = (patient.medical_history or "").lower()
    is_male = patient.gender.strip().lower() in ["male", "m"]

    sbp = latest_m.systolic_bp if latest_m and latest_m.systolic_bp else 120.0
    dbp = latest_m.diastolic_bp if latest_m and latest_m.diastolic_bp else 80.0
    gluc = latest_m.glucose if latest_m and latest_m.glucose else 100.0
    hr = latest_m.heart_rate if latest_m and latest_m.heart_rate else 72.0

    features = {}
    d = disease.lower()

    if d in ["cardiovascular", "cardio"]:
        features = {
            "age": patient.age,
            "gender": 2 if is_male else 1,
            "height": h,
            "weight": w,
            "ap_hi": sbp,
            "ap_lo": dbp,
            "cholesterol": 2 if ("cholesterol" in med_hist or "lipid" in med_hist) else 1,
            "gluc": 2 if gluc > 125.0 else 1,
            "smoke": 1 if "smok" in med_hist else 0,
            "alco": 1 if "alco" in med_hist else 0,
            "active": 0 if "sedentary" in med_hist else 1,
            "bmi": bmi
        }

    elif d in ["diabetes"]:
        features = {
            "Pregnancies": 2 if (not is_male and patient.age > 28) else 0,
            "Glucose": gluc,
            "BloodPressure": dbp,
            "SkinThickness": 29.0,
            "Insulin": 135.0 if gluc > 130 else 105.0,
            "BMI": bmi,
            "DiabetesPedigreeFunction": 0.58 if "diabet" in med_hist else 0.35,
            "Age": patient.age
        }

    elif d in ["kidney", "ckd"]:
        features = {
            "age": float(patient.age),
            "bp": sbp,
            "sg": 1.020,
            "al": 2.0 if sbp > 140.0 else 0.0,
            "su": 1.0 if gluc > 135.0 else 0.0,
            "rbc": "normal",
            "pc": "normal",
            "pcc": "notpresent",
            "ba": "notpresent",
            "bgr": gluc,
            "bu": 38.0,
            "sc": 1.2,
            "sod": 138.0,
            "pot": 4.4,
            "hemo": 14.2,
            "pcv": 42.0,
            "wc": 7500.0,
            "rc": 4.8,
            "htn": "yes" if (sbp >= 140 or "hypertens" in med_hist) else "no",
            "dm": "yes" if (gluc >= 140 or "diabet" in med_hist) else "no",
            "cad": "yes" if ("coronary" in med_hist or "cad" in med_hist) else "no",
            "appet": "good",
            "pe": "yes" if ("edema" in med_hist or "swell" in med_hist) else "no",
            "ane": "no"
        }

    elif d in ["liver"]:
        features = {
            "Age": patient.age,
            "Gender": "Male" if is_male else "Female",
            "Total_Bilirubin": 1.1,
            "Direct_Bilirubin": 0.4,
            "Alkaline_Phosphotase": 190.0,
            "Alamine_Aminotransferase": 28.0,
            "Aspartate_Aminotransferase": 32.0,
            "Total_Protiens": 6.8,
            "Albumin": 3.4,
            "Albumin_and_Globulin_Ratio": 0.94
        }

    if custom_overrides:
        features.update(custom_overrides)

    return features


def execute_disease_prediction(
    disease: str,
    patient_id: int,
    custom_features: Optional[Dict[str, Any]],
    db: Session
) -> Dict[str, Any]:
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    # Fetch longitudinal telemetry
    measurements = (
        db.query(HealthMeasurement)
        .filter(HealthMeasurement.patient_id == patient_id)
        .order_by(HealthMeasurement.timestamp.asc())
        .all()
    )
    latest_m = measurements[-1] if measurements else None

    # Prepare features
    features = build_patient_disease_features(disease, patient, latest_m, custom_features)

    # Run ML Model + SHAP
    raw_res = run_ml_prediction(disease, features)

    prob = raw_res["risk_probability"]
    level = raw_res["risk_level"]
    top_shap = raw_res["top_features"]

    # Save Prediction Record
    pred_record = Prediction(
        patient_id=patient_id,
        timestamp=datetime.utcnow(),
        disease=raw_res["disease"],
        risk_probability=prob,
        risk_level=level,
        model_version="1.0.0"
    )
    db.add(pred_record)
    db.commit()
    db.refresh(pred_record)

    # Save Explanations
    for item in top_shap:
        exp_record = Explanation(
            prediction_id=pred_record.id,
            feature=item["feature"],
            impact=item["impact"],
            direction=item["direction"]
        )
        db.add(exp_record)
    db.commit()

    # Format Dual-Tier XAI
    xai_data = format_xai_output(disease, level, top_shap)

    # Evaluate Clinical Alert
    m_dicts = [
        {
            "timestamp": m.timestamp,
            "heart_rate": m.heart_rate,
            "systolic_bp": m.systolic_bp,
            "diastolic_bp": m.diastolic_bp,
            "glucose": m.glucose,
            "spo2": m.spo2,
            "weight": m.weight
        }
        for m in measurements
    ]
    baseline_metrics = compute_personal_baseline(m_dicts)
    trend_metrics = compute_vitals_trends(m_dicts)

    alert_eval = evaluate_clinical_alert(
        disease=disease,
        risk_probability=prob,
        risk_level=level,
        baseline_metrics=baseline_metrics,
        trend_metrics=trend_metrics,
        recent_measurements=m_dicts
    )

    alert_record = None
    if alert_eval["severity"] in ["AMBER", "RED"]:
        # Check if an identical active alert exists to avoid duplicates
        existing_alert = (
            db.query(Alert)
            .filter(
                Alert.patient_id == patient_id,
                Alert.disease == alert_eval["disease"],
                Alert.status == "ACTIVE"
            )
            .first()
        )
        if existing_alert:
            existing_alert.severity = alert_eval["severity"]
            existing_alert.message = alert_eval["message"]
            existing_alert.timestamp = datetime.utcnow()
            db.commit()
            alert_record = existing_alert
        else:
            new_alert = Alert(
                patient_id=patient_id,
                disease=alert_eval["disease"],
                severity=alert_eval["severity"],
                message=alert_eval["message"],
                timestamp=datetime.utcnow(),
                status="ACTIVE"
            )
            db.add(new_alert)
            db.commit()
            db.refresh(new_alert)
            alert_record = new_alert

    return {
        "id": pred_record.id,
        "patient_id": patient_id,
        "timestamp": pred_record.timestamp,
        "disease": pred_record.disease,
        "risk_probability": prob,
        "risk_level": level,
        "model_version": pred_record.model_version,
        "explanations": top_shap,
        "patient_explanation": xai_data["patient_explanation"],
        "doctor_technical": xai_data["doctor_technical"],
        "alert": alert_eval
    }


@router.post("/predict/{disease}", response_model=PredictionResponse)
def predict_single_disease(
    disease: str,
    req: PredictionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Runs ML prediction + SHAP explainability for a specific disease,
    stores results in the database, and evaluates smart clinical alerts.
    """
    result = execute_disease_prediction(disease, req.patient_id, req.custom_features, db)
    return PredictionResponse(
        id=result["id"],
        patient_id=result["patient_id"],
        timestamp=result["timestamp"],
        disease=result["disease"],
        risk_probability=result["risk_probability"],
        risk_level=result["risk_level"],
        model_version=result["model_version"],
        explanations=[
            ExplanationResponse(
                feature=e["feature"],
                impact=e["impact"],
                direction=e["direction"]
            )
            for e in result["explanations"]
        ],
        patient_explanation=result["patient_explanation"],
        alert=result["alert"]
    )


@router.post("/predict/all/{patient_id}", response_model=MultiDiseasePredictionResponse)
def predict_all_diseases(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Executes all 4 disease models simultaneously using patient profile + latest vitals,
    evaluates multi-disease risk trajectories, and updates smart clinical alerts.
    """
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    diseases = ["cardiovascular", "diabetes", "kidney", "liver"]
    all_results = {}

    for d in diseases:
        res = execute_disease_prediction(d, patient_id, None, db)
        all_results[d] = res

    # Compute updated longitudinal trajectory
    all_preds = (
        db.query(Prediction)
        .filter(Prediction.patient_id == patient_id)
        .order_by(Prediction.timestamp.asc())
        .all()
    )
    pred_dicts = [
        {
            "disease": p.disease,
            "risk_probability": p.risk_probability,
            "risk_level": p.risk_level,
            "timestamp": p.timestamp
        }
        for p in all_preds
    ]
    trajectory_info = compute_risk_trajectory(pred_dicts)

    # Active alerts
    active_alerts = (
        db.query(Alert)
        .filter(Alert.patient_id == patient_id, Alert.status == "ACTIVE")
        .all()
    )
    alert_dicts = [
        {
            "id": a.id,
            "disease": a.disease,
            "severity": a.severity,
            "message": a.message,
            "timestamp": a.timestamp.isoformat()
        }
        for a in active_alerts
    ]

    return MultiDiseasePredictionResponse(
        patient_id=patient_id,
        timestamp=datetime.utcnow(),
        predictions=all_results,
        risk_trajectory=trajectory_info["trajectory"],
        overall_monitoring_status=trajectory_info["overall_monitoring_status"],
        active_alerts=alert_dicts
    )


@router.get("/predictions/{patient_id}")
def get_patient_predictions(
    patient_id: int,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    preds = (
        db.query(Prediction)
        .filter(Prediction.patient_id == patient_id)
        .order_by(Prediction.timestamp.desc())
        .limit(limit)
        .all()
    )

    results = []
    for p in preds:
        results.append({
            "id": p.id,
            "patient_id": p.patient_id,
            "timestamp": p.timestamp.isoformat(),
            "disease": p.disease,
            "risk_probability": p.risk_probability,
            "risk_level": p.risk_level,
            "model_version": p.model_version,
            "explanations": [
                {"feature": e.feature, "impact": e.impact, "direction": e.direction}
                for e in p.explanations
            ]
        })
    return results


@router.get("/trends/{patient_id}", response_model=TrendResponse)
def get_patient_trends(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Computes vitals history, personal statistical baseline, linear regression slopes,
    trend directions, and risk trajectories for a given patient.
    """
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    measurements = (
        db.query(HealthMeasurement)
        .filter(HealthMeasurement.patient_id == patient_id)
        .order_by(HealthMeasurement.timestamp.asc())
        .all()
    )

    m_dicts = [
        {
            "id": m.id,
            "timestamp": m.timestamp.isoformat(),
            "heart_rate": m.heart_rate,
            "systolic_bp": m.systolic_bp,
            "diastolic_bp": m.diastolic_bp,
            "glucose": m.glucose,
            "spo2": m.spo2,
            "temperature": m.temperature,
            "weight": m.weight
        }
        for m in measurements
    ]

    baseline = compute_personal_baseline(m_dicts)
    trends = compute_vitals_trends(m_dicts)

    preds = (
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
        for p in preds
    ]
    trajectory_info = compute_risk_trajectory(p_dicts)

    return TrendResponse(
        patient_id=patient_id,
        baseline=baseline,
        trends=trends,
        risk_trajectory=trajectory_info["trajectory"],
        overall_monitoring_status=trajectory_info["overall_monitoring_status"],
        vitals_history=m_dicts
    )


@router.get("/explanations/{prediction_id}")
def get_prediction_explanations(
    prediction_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    pred = db.query(Prediction).filter(Prediction.id == prediction_id).first()
    if not pred:
        raise HTTPException(status_code=404, detail="Prediction record not found")

    exps = (
        db.query(Explanation)
        .filter(Explanation.prediction_id == prediction_id)
        .all()
    )
    raw_shap = [
        {"feature": e.feature, "impact": e.impact, "direction": e.direction}
        for e in exps
    ]

    formatted = format_xai_output(pred.disease, pred.risk_level, raw_shap)
    return {
        "prediction_id": pred.id,
        "disease": pred.disease,
        "risk_probability": pred.risk_probability,
        "risk_level": pred.risk_level,
        "timestamp": pred.timestamp.isoformat(),
        "patient_explanation": formatted["patient_explanation"],
        "doctor_technical": formatted["doctor_technical"]
    }
