"""
Automated Test Suite for PT028 FastAPI Backend.
Verifies all authentication, patient, telemetry, prediction, XAI, trend, alert, and simulator endpoints.
"""

import os
import sys
from fastapi.testclient import TestClient

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from backend.main import app

client = TestClient(app)


def run_tests():
    print("=" * 80)
    print("RUNNING AUTOMATED VERIFICATION SUITE FOR PT028 BACKEND")
    print("=" * 80)

    # 1. Health check
    res = client.get("/")
    assert res.status_code == 200, f"Health check failed: {res.text}"
    print("✔ 1. GET / -> Healthy (200 OK)")

    # 2. Auth - Doctor Login
    login_doc = client.post("/auth/login", json={"email": "doctor@pt028.com", "password": "doctor123"})
    assert login_doc.status_code == 200, f"Doctor login failed: {login_doc.text}"
    doc_token = login_doc.json()["access_token"]
    doc_headers = {"Authorization": f"Bearer {doc_token}"}
    print("✔ 2. POST /auth/login (Doctor) -> Token granted (200 OK)")

    # 3. Auth - Patient Login (Rahul Sharma)
    login_pat = client.post("/auth/login", json={"email": "rahul@pt028.com", "password": "patient123"})
    assert login_pat.status_code == 200, f"Patient login failed: {login_pat.text}"
    pat_token = login_pat.json()["access_token"]
    pat_headers = {"Authorization": f"Bearer {pat_token}"}
    rahul_id = login_pat.json()["user"]["patient_id"]
    print(f"✔ 3. POST /auth/login (Rahul Sharma, patient_id={rahul_id}) -> Token granted (200 OK)")

    # 4. GET /patients (Doctor list view)
    res_patients = client.get("/patients", headers=doc_headers)
    assert res_patients.status_code == 200
    patients_list = res_patients.json()
    assert len(patients_list) >= 5
    print(f"✔ 4. GET /patients -> Retrieved {len(patients_list)} patients (200 OK)")

    # 5. GET /patients/{id}
    res_p1 = client.get(f"/patients/{rahul_id}", headers=doc_headers)
    assert res_p1.status_code == 200
    p1_data = res_p1.json()
    assert p1_data["name"] == "Rahul Sharma"
    print(f"✔ 5. GET /patients/{rahul_id} -> {p1_data['name']} (Age: {p1_data['age']}, BMI: {p1_data['bmi']}) (200 OK)")

    # 6. GET /measurements/{patient_id}
    res_m = client.get(f"/measurements/{rahul_id}", headers=doc_headers)
    assert res_m.status_code == 200
    measurements = res_m.json()
    assert len(measurements) >= 7
    print(f"✔ 6. GET /measurements/{rahul_id} -> {len(measurements)} longitudinal readings (200 OK)")

    # 7. POST /measurements
    new_m = {
        "patient_id": rahul_id,
        "heart_rate": 92.0,
        "systolic_bp": 150.0,
        "diastolic_bp": 95.0,
        "glucose": 148.0,
        "spo2": 96.4,
        "temperature": 37.0,
        "weight": 85.0
    }
    res_post_m = client.post("/measurements", json=new_m, headers=doc_headers)
    assert res_post_m.status_code == 201
    print(f"✔ 7. POST /measurements -> Recorded new vitals measurement #{res_post_m.json()['id']} (201 Created)")

    # 8. GET /trends/{patient_id}
    res_trends = client.get(f"/trends/{rahul_id}", headers=doc_headers)
    assert res_trends.status_code == 200
    trends_data = res_trends.json()
    sbp_slope = trends_data["trends"]["systolic_bp"]["slope"]
    sbp_trend = trends_data["trends"]["systolic_bp"]["trend_direction"]
    traj = trends_data["risk_trajectory"]
    status_str = trends_data["overall_monitoring_status"]
    print(f"✔ 8. GET /trends/{rahul_id} -> SBP Slope: {sbp_slope:+.4f} ({sbp_trend}), Trajectory: [{traj}], Status: [{status_str}] (200 OK)")

    # 9. POST /predict/cardiovascular
    pred_req = {"patient_id": rahul_id}
    res_pred = client.post("/predict/cardiovascular", json=pred_req, headers=doc_headers)
    assert res_pred.status_code == 200
    pred_data = res_pred.json()
    pred_id = pred_data["id"]
    print(
        f"✔ 9. POST /predict/cardiovascular -> Risk: {pred_data['risk_probability']}% "
        f"({pred_data['risk_level']}), Top Factor: {pred_data['explanations'][0]['feature']} (200 OK)"
    )

    # 10. GET /explanations/{prediction_id}
    res_exp = client.get(f"/explanations/{pred_id}", headers=doc_headers)
    assert res_exp.status_code == 200
    exp_data = res_exp.json()
    print(f"✔ 10. GET /explanations/{pred_id} ->")
    print(f"      Patient Text: \"{exp_data['patient_explanation']}\"")
    print(f"      Doctor Chart Factors: {len(exp_data['doctor_technical'])} features quantified (200 OK)")

    # 11. POST /predict/all/{patient_id}
    res_all = client.post(f"/predict/all/{rahul_id}", headers=doc_headers)
    assert res_all.status_code == 200
    all_preds = res_all.json()
    print(f"✔ 11. POST /predict/all/{rahul_id} -> All 4 models evaluated simultaneously:")
    for dis, info in all_preds["predictions"].items():
        print(f"      - {dis.capitalize():<14}: {info['risk_probability']}% ({info['risk_level']})")
    print(f"      Composite Trajectory: [{all_preds['risk_trajectory']}] (200 OK)")

    # 12. GET /alerts
    res_alerts = client.get("/alerts", headers=doc_headers)
    assert res_alerts.status_code == 200
    alerts = res_alerts.json()
    assert len(alerts) > 0
    first_alert = alerts[0]
    print(f"✔ 12. GET /alerts -> {len(alerts)} alerts (Latest: {first_alert['severity']} - {first_alert['disease']}) (200 OK)")

    # 13. POST /alerts/{id}/acknowledge
    res_ack = client.post(f"/alerts/{first_alert['id']}/acknowledge", headers=doc_headers)
    assert res_ack.status_code == 200
    assert res_ack.json()["status"] == "ACKNOWLEDGED"
    print(f"✔ 13. POST /alerts/{first_alert['id']}/acknowledge -> Status: ACKNOWLEDGED (200 OK)")

    # 14. POST /simulate/{patient_id}/next-day
    res_sim = client.post(f"/simulate/{rahul_id}/next-day", headers=doc_headers)
    assert res_sim.status_code == 201
    sim_data = res_sim.json()
    injected = sim_data["injected_vitals"]
    print(f"✔ 14. POST /simulate/{rahul_id}/next-day ->")
    print(f"      Injected Vitals: BP {injected['systolic_bp']}/{injected['diastolic_bp']}, HR {injected['heart_rate']}, Glucose {injected['glucose']}")
    print(f"      Updated Risk Trajectory: [{sim_data['risk_trajectory']}]")
    print(f"      Overall Monitoring Status: [{sim_data['overall_monitoring_status']}] (201 Created)")

    print("\n" + "=" * 80)
    print("ALL 14 BACKEND TESTS PASSED WITH ZERO ERRORS!")
    print("=" * 80)


if __name__ == "__main__":
    run_tests()
