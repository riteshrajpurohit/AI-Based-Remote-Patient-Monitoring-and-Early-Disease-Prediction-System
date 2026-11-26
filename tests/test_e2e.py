"""
End-to-End Verification Test Suite for PT028.
Verifies:
1. All 4 ML models and SHAP explainability pipelines.
2. Auth, Measurement Ingestion, Prediction, Trend/Baseline calculations, and Alert Escalation.
3. Patient Monitoring Simulator shifting trajectory over 5 consecutive simulated days.
"""

import os
import sys
import pytest
from fastapi.testclient import TestClient

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from backend.main import app
from backend.database import SessionLocal
from backend.models import User, Patient, HealthMeasurement, Alert
from predict import predict as run_ml_predict

client = TestClient(app)


# =========================================================================
# TEST 1: ML MODELS & SHAP EXPLAINABILITY INTEGRITY
# =========================================================================
def test_ml_models_and_shap_explainability():
    """Verifies all 4 models load, predict valid probabilities, and return 5 SHAP features."""
    diseases_to_test = {
        "cardiovascular": {
            "age": 55, "gender": 2, "height": 170, "weight": 85.0,
            "ap_hi": 145, "ap_lo": 92, "cholesterol": 2, "gluc": 1,
            "smoke": 1, "alco": 0, "active": 0
        },
        "diabetes": {
            "Pregnancies": 3, "Glucose": 155.0, "BloodPressure": 88.0,
            "SkinThickness": 32.0, "Insulin": 170.0, "BMI": 34.0,
            "DiabetesPedigreeFunction": 0.60, "Age": 48
        },
        "kidney": {
            "age": 58.0, "bp": 90.0, "sg": 1.015, "al": 2.0, "su": 0.0,
            "rbc": "normal", "pc": "abnormal", "pcc": "present", "ba": "notpresent",
            "bgr": 135.0, "bu": 55.0, "sc": 2.2, "sod": 134.0, "pot": 4.6,
            "hemo": 11.0, "pcv": 32.0, "wc": 9000.0, "rc": 3.8,
            "htn": "yes", "dm": "yes", "cad": "no", "appet": "poor", "pe": "yes", "ane": "yes"
        },
        "liver": {
            "Age": 56, "Gender": "Male", "Total_Bilirubin": 2.6,
            "Direct_Bilirubin": 1.3, "Alkaline_Phosphotase": 290.0,
            "Alamine_Aminotransferase": 65.0, "Aspartate_Aminotransferase": 80.0,
            "Total_Protiens": 6.5, "Albumin": 3.0, "Albumin_and_Globulin_Ratio": 0.82
        }
    }

    for disease, sample_input in diseases_to_test.items():
        res = run_ml_predict(disease, sample_input)
        assert "risk_probability" in res, f"{disease} missing risk_probability"
        assert 0.0 <= res["risk_probability"] <= 100.0, f"Invalid probability for {disease}"
        assert res["risk_level"] in ["LOW", "MEDIUM", "HIGH"], f"Invalid risk_level for {disease}"
        
        top_feat = res["top_features"]
        assert len(top_feat) == 5, f"{disease} did not return top 5 SHAP features"
        for f in top_feat:
            assert "feature" in f and "impact" in f and "direction" in f
            assert f["impact"] >= 0.0
            assert f["direction"] in ["increases risk", "decreases risk"]


# =========================================================================
# TEST 2: AUTHENTICATION & JWT ROLE ENFORCEMENT
# =========================================================================
def test_authentication_and_jwt_roles():
    """Verifies login, token issuance, role permissions, and unauthorized blocks."""
    # 1. Doctor login
    res_doc = client.post("/auth/login", json={"email": "doctor@pt028.com", "password": "doctor123"})
    assert res_doc.status_code == 200
    doc_token = res_doc.json()["access_token"]
    assert doc_token is not None

    # 2. Patient login (Rahul Sharma)
    res_pat = client.post("/auth/login", json={"email": "rahul@pt028.com", "password": "patient123"})
    assert res_pat.status_code == 200
    pat_token = res_pat.json()["access_token"]
    assert pat_token is not None

    # 3. Block unauthorized access
    res_unauth = client.get("/patients")
    assert res_unauth.status_code == 401


# =========================================================================
# TEST 3: MEASUREMENT INGESTION (MANUAL & CSV)
# =========================================================================
def test_measurement_ingestion():
    """Verifies single telemetry posting and CSV batch upload."""
    res_doc = client.post("/auth/login", json={"email": "doctor@pt028.com", "password": "doctor123"})
    doc_token = res_doc.json()["access_token"]
    headers = {"Authorization": f"Bearer {doc_token}"}

    # Record manual measurement
    meas_payload = {
        "patient_id": 1,
        "heart_rate": 88.0,
        "systolic_bp": 142.0,
        "diastolic_bp": 92.0,
        "glucose": 136.0,
        "spo2": 97.2,
        "temperature": 36.8,
        "weight": 84.5
    }
    res = client.post("/measurements", json=meas_payload, headers=headers)
    assert res.status_code == 201
    assert res.json()["systolic_bp"] == 142.0

    # Test CSV upload
    csv_content = (
        "day,heart_rate,systolic_bp,diastolic_bp,glucose,spo2,temperature,weight\n"
        "1,72,120,80,95,98.5,36.5,84.0\n"
        "2,74,122,80,98,98.3,36.6,84.1\n"
    )
    files = {"file": ("wearable_sample.csv", csv_content, "text/csv")}
    res_csv = client.post("/measurements/upload-csv/1", files=files, headers=headers)
    assert res_csv.status_code == 201
    assert res_csv.json()["records_count"] == 2


# =========================================================================
# TEST 4: PREDICTION & DUAL-TIER XAI PIPELINE
# =========================================================================
def test_prediction_and_dual_tier_xai():
    """Verifies single and multi-disease predictions with patient and doctor XAI outputs."""
    res_doc = client.post("/auth/login", json={"email": "doctor@pt028.com", "password": "doctor123"})
    headers = {"Authorization": f"Bearer {res_doc.json()['access_token']}"}

    # Run multi-disease prediction
    res_all = client.post("/predict/all/1", headers=headers)
    assert res_all.status_code == 200
    data = res_all.json()
    assert "predictions" in data
    assert "cardiovascular" in data["predictions"]
    assert "diabetes" in data["predictions"]
    assert "kidney" in data["predictions"]
    assert "liver" in data["predictions"]

    cardio_pred_id = data["predictions"]["cardiovascular"]["id"]

    # Verify Dual-tier XAI
    res_xai = client.get(f"/explanations/{cardio_pred_id}", headers=headers)
    assert res_xai.status_code == 200
    xai_data = res_xai.json()
    
    # Tier 1: Patient Friendly Text
    assert "patient_explanation" in xai_data
    assert len(xai_data["patient_explanation"]) > 20
    assert "blood pressure" in xai_data["patient_explanation"].lower() or "risk" in xai_data["patient_explanation"].lower()

    # Tier 2: Doctor Technical Structured Factors
    assert "doctor_technical" in xai_data
    assert len(xai_data["doctor_technical"]) == 5
    for item in xai_data["doctor_technical"]:
        assert "display_name" in item
        assert "shap_value" in item
        assert "relative_importance_pct" in item


# =========================================================================
# TEST 5: TREND & PERSONAL BASELINE ENGINE
# =========================================================================
def test_trend_and_baseline_calculation():
    """Verifies statistical baselines, 7-day rolling averages, and linear regression slopes."""
    res_doc = client.post("/auth/login", json={"email": "doctor@pt028.com", "password": "doctor123"})
    headers = {"Authorization": f"Bearer {res_doc.json()['access_token']}"}

    res = client.get("/trends/1", headers=headers)
    assert res.status_code == 200
    trend_data = res.json()

    # Personal baseline metrics
    assert "baseline" in trend_data
    assert "systolic_bp" in trend_data["baseline"]
    assert "mean" in trend_data["baseline"]["systolic_bp"]
    assert "percent_deviation" in trend_data["baseline"]["systolic_bp"]

    # Trend slopes & directions
    assert "trends" in trend_data
    assert "systolic_bp" in trend_data["trends"]
    assert "slope" in trend_data["trends"]["systolic_bp"]
    assert trend_data["trends"]["systolic_bp"]["trend_direction"] in ["INCREASING", "STABLE", "DECREASING"]

    # Trajectory & Status
    assert "risk_trajectory" in trend_data
    assert "overall_monitoring_status" in trend_data


# =========================================================================
# TEST 6: SMART ALERT ESCALATION & ACKNOWLEDGMENT
# =========================================================================
def test_smart_alert_escalation():
    """Verifies alert evaluation, severity assignment (GREEN, AMBER, RED), and acknowledgment."""
    res_doc = client.post("/auth/login", json={"email": "doctor@pt028.com", "password": "doctor123"})
    headers = {"Authorization": f"Bearer {res_doc.json()['access_token']}"}

    res_alerts = client.get("/alerts?patient_id=1", headers=headers)
    assert res_alerts.status_code == 200
    alerts = res_alerts.json()
    assert len(alerts) > 0

    target_alert = alerts[0]
    assert target_alert["severity"] in ["GREEN", "AMBER", "RED"]

    # Acknowledge alert
    ack_res = client.post(f"/alerts/{target_alert['id']}/acknowledge", headers=headers)
    assert ack_res.status_code == 200
    assert ack_res.json()["status"] == "ACKNOWLEDGED"


# =========================================================================
# TEST 7: PATIENT MONITORING SIMULATOR 5-DAY SHIFT
# =========================================================================
def test_patient_simulator_5_day_trajectory_shift():
    """Simulates 5 consecutive days of clinical deterioration on Rahul Sharma and verifies trajectory shift."""
    res_doc = client.post("/auth/login", json={"email": "doctor@pt028.com", "password": "doctor123"})
    headers = {"Authorization": f"Bearer {res_doc.json()['access_token']}"}

    # Initial measurement count
    init_meas = client.get("/measurements/1", headers=headers).json()
    init_count = len(init_meas)

    # Execute 5 consecutive day simulations
    last_sim = None
    for step in range(1, 6):
        sim_res = client.post("/simulate/1/next-day", headers=headers)
        assert sim_res.status_code == 201, f"Simulation step {step} failed"
        last_sim = sim_res.json()
        assert last_sim["status"] == "success"

    # Verify 5 measurements were added
    after_meas = client.get("/measurements/1", headers=headers).json()
    assert len(after_meas) == init_count + 5

    # Verify updated trajectory & alerts
    assert "HIGH" in last_sim["risk_trajectory"]
    assert last_sim["overall_monitoring_status"] == "HIGH RISK"
    assert last_sim["injected_vitals"]["systolic_bp"] > 140.0
