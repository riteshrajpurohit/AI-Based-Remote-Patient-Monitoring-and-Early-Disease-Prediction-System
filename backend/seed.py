"""
Database Seed Script for PT028.
Populates SQLite database (healthcare.db) with:
1. Doctor account (doctor@pt028.com / doctor123)
2. 5 realistic Patient profiles, featuring Flagship Viva patient Rahul Sharma (rahul@pt028.com / patient123)
3. 7 days of longitudinal health measurements per patient
4. Seeded ML predictions, SHAP explanations, and Smart Clinical Alerts.
"""

import os
import sys
from datetime import datetime, timedelta

# Add root directory to sys.path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from backend.database import engine, SessionLocal, Base
from backend.models import User, Patient, HealthMeasurement, Prediction, Explanation, Alert
from backend.auth import get_password_hash
from backend.routers.prediction_router import execute_disease_prediction


def seed_database():
    print("=" * 70)
    print("PT028: Seeding Database (healthcare.db)...")
    print("=" * 70)

    # Recreate tables cleanly
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        # 1. Create Doctor Account
        doctor_user = User(
            name="Dr. Ananya Rao",
            email="doctor@pt028.com",
            password_hash=get_password_hash("doctor123"),
            role="doctor"
        )
        db.add(doctor_user)
        db.commit()
        db.refresh(doctor_user)
        print(f"[SEED] Created Doctor Account: {doctor_user.email} (Role: doctor)")

        # 2. Define 5 Patients
        patient_definitions = [
            {
                "name": "Rahul Sharma",
                "email": "rahul@pt028.com",
                "password": "patient123",
                "age": 42,
                "gender": "Male",
                "height": 172.0,
                "weight": 84.0,  # BMI ~ 28.4
                "medical_history": "Borderline hypertension, family history of type 2 diabetes.",
                # 7-day longitudinal deteriorating trend
                "measurements": [
                    {"day_offset": 7, "hr": 72, "sbp": 122, "dbp": 78, "gluc": 98.0, "spo2": 98.5, "temp": 36.6, "wt": 83.8},
                    {"day_offset": 6, "hr": 74, "sbp": 124, "dbp": 80, "gluc": 102.0, "spo2": 98.4, "temp": 36.7, "wt": 83.9},
                    {"day_offset": 5, "hr": 76, "sbp": 128, "dbp": 82, "gluc": 108.0, "spo2": 98.2, "temp": 36.6, "wt": 84.0},
                    {"day_offset": 4, "hr": 79, "sbp": 134, "dbp": 85, "gluc": 118.0, "spo2": 97.9, "temp": 36.8, "wt": 84.1},
                    {"day_offset": 3, "hr": 82, "sbp": 138, "dbp": 88, "gluc": 126.0, "spo2": 97.5, "temp": 36.8, "wt": 84.3},
                    {"day_offset": 2, "hr": 86, "sbp": 144, "dbp": 92, "gluc": 138.0, "spo2": 97.0, "temp": 36.9, "wt": 84.6},
                    {"day_offset": 1, "hr": 90, "sbp": 148, "dbp": 94, "gluc": 146.0, "spo2": 96.6, "temp": 37.0, "wt": 84.8}
                ]
            },
            {
                "name": "Priya Patel",
                "email": "priya@pt028.com",
                "password": "patient123",
                "age": 35,
                "gender": "Female",
                "height": 162.0,
                "weight": 58.0,  # BMI ~ 22.1
                "medical_history": "Healthy, regular exercise, no prior chronic conditions.",
                # 7-day stable normal vitals
                "measurements": [
                    {"day_offset": 7, "hr": 68, "sbp": 116, "dbp": 74, "gluc": 92.0, "spo2": 98.8, "temp": 36.5, "wt": 58.0},
                    {"day_offset": 6, "hr": 69, "sbp": 115, "dbp": 75, "gluc": 90.0, "spo2": 98.7, "temp": 36.6, "wt": 58.1},
                    {"day_offset": 5, "hr": 67, "sbp": 118, "dbp": 76, "gluc": 94.0, "spo2": 98.9, "temp": 36.5, "wt": 58.0},
                    {"day_offset": 4, "hr": 70, "sbp": 114, "dbp": 73, "gluc": 91.0, "spo2": 98.6, "temp": 36.6, "wt": 57.9},
                    {"day_offset": 3, "hr": 68, "sbp": 117, "dbp": 75, "gluc": 93.0, "spo2": 98.8, "temp": 36.5, "wt": 58.0},
                    {"day_offset": 2, "hr": 67, "sbp": 115, "dbp": 74, "gluc": 89.0, "spo2": 98.7, "temp": 36.6, "wt": 58.0},
                    {"day_offset": 1, "hr": 68, "sbp": 116, "dbp": 74, "gluc": 91.0, "spo2": 98.8, "temp": 36.5, "wt": 58.0}
                ]
            },
            {
                "name": "Amit Verma",
                "email": "amit@pt028.com",
                "password": "patient123",
                "age": 58,
                "gender": "Male",
                "height": 175.0,
                "weight": 89.0,  # BMI ~ 29.1
                "medical_history": "Stage 2 hypertension, kidney disease watch, elevated creatinine.",
                # 7-day elevated hypertensive vitals
                "measurements": [
                    {"day_offset": 7, "hr": 78, "sbp": 142, "dbp": 90, "gluc": 114.0, "spo2": 97.4, "temp": 36.6, "wt": 88.5},
                    {"day_offset": 6, "hr": 80, "sbp": 145, "dbp": 92, "gluc": 118.0, "spo2": 97.2, "temp": 36.7, "wt": 88.7},
                    {"day_offset": 5, "hr": 82, "sbp": 146, "dbp": 93, "gluc": 122.0, "spo2": 97.0, "temp": 36.8, "wt": 88.9},
                    {"day_offset": 4, "hr": 81, "sbp": 148, "dbp": 94, "gluc": 120.0, "spo2": 96.9, "temp": 36.7, "wt": 89.0},
                    {"day_offset": 3, "hr": 84, "sbp": 150, "dbp": 95, "gluc": 125.0, "spo2": 96.8, "temp": 36.8, "wt": 89.2},
                    {"day_offset": 2, "hr": 85, "sbp": 152, "dbp": 96, "gluc": 128.0, "spo2": 96.7, "temp": 36.9, "wt": 89.3},
                    {"day_offset": 1, "hr": 87, "sbp": 155, "dbp": 98, "gluc": 132.0, "spo2": 96.5, "temp": 36.8, "wt": 89.5}
                ]
            },
            {
                "name": "Sunita Sharma",
                "email": "sunita@pt028.com",
                "password": "patient123",
                "age": 62,
                "gender": "Female",
                "height": 156.0,
                "weight": 72.0,  # BMI ~ 29.6
                "medical_history": "Type 2 diabetes mellitus, mild retinopathy, sedentary lifestyle.",
                # 7-day hyperglycemic vitals
                "measurements": [
                    {"day_offset": 7, "hr": 75, "sbp": 130, "dbp": 82, "gluc": 154.0, "spo2": 97.5, "temp": 36.6, "wt": 71.8},
                    {"day_offset": 6, "hr": 76, "sbp": 132, "dbp": 84, "gluc": 158.0, "spo2": 97.3, "temp": 36.7, "wt": 71.9},
                    {"day_offset": 5, "hr": 74, "sbp": 128, "dbp": 82, "gluc": 152.0, "spo2": 97.6, "temp": 36.6, "wt": 72.0},
                    {"day_offset": 4, "hr": 78, "sbp": 135, "dbp": 85, "gluc": 165.0, "spo2": 97.2, "temp": 36.8, "wt": 72.1},
                    {"day_offset": 3, "hr": 80, "sbp": 136, "dbp": 86, "gluc": 172.0, "spo2": 97.0, "temp": 36.7, "wt": 72.2},
                    {"day_offset": 2, "hr": 81, "sbp": 138, "dbp": 88, "gluc": 180.0, "spo2": 96.8, "temp": 36.9, "wt": 72.3},
                    {"day_offset": 1, "hr": 83, "sbp": 140, "dbp": 88, "gluc": 185.0, "spo2": 96.6, "temp": 36.8, "wt": 72.5}
                ]
            },
            {
                "name": "Vikram Singh",
                "email": "vikram@pt028.com",
                "password": "patient123",
                "age": 50,
                "gender": "Male",
                "height": 170.0,
                "weight": 76.0,  # BMI ~ 26.3
                "medical_history": "Episodic palpitations, work-related stress, acute BP spikes.",
                # 7-day with acute spike on Day 2-1
                "measurements": [
                    {"day_offset": 7, "hr": 72, "sbp": 120, "dbp": 78, "gluc": 96.0, "spo2": 98.4, "temp": 36.6, "wt": 76.0},
                    {"day_offset": 6, "hr": 74, "sbp": 122, "dbp": 80, "gluc": 98.0, "spo2": 98.3, "temp": 36.6, "wt": 76.1},
                    {"day_offset": 5, "hr": 73, "sbp": 121, "dbp": 79, "gluc": 95.0, "spo2": 98.5, "temp": 36.5, "wt": 76.0},
                    {"day_offset": 4, "hr": 75, "sbp": 125, "dbp": 82, "gluc": 100.0, "spo2": 98.1, "temp": 36.7, "wt": 76.2},
                    {"day_offset": 3, "hr": 88, "sbp": 142, "dbp": 92, "gluc": 115.0, "spo2": 97.4, "temp": 36.8, "wt": 76.3},
                    {"day_offset": 2, "hr": 112, "sbp": 168, "dbp": 102, "gluc": 142.0, "spo2": 94.8, "temp": 37.1, "wt": 76.5},
                    {"day_offset": 1, "hr": 118, "sbp": 174, "dbp": 106, "gluc": 150.0, "spo2": 94.2, "temp": 37.2, "wt": 76.6}
                ]
            }
        ]

        now = datetime.utcnow()
        created_patients = []

        for p_def in patient_definitions:
            u = User(
                name=p_def["name"],
                email=p_def["email"],
                password_hash=get_password_hash(p_def["password"]),
                role="patient"
            )
            db.add(u)
            db.commit()
            db.refresh(u)

            pat = Patient(
                user_id=u.id,
                age=p_def["age"],
                gender=p_def["gender"],
                height=p_def["height"],
                weight=p_def["weight"],
                medical_history=p_def["medical_history"]
            )
            db.add(pat)
            db.commit()
            db.refresh(pat)
            created_patients.append((pat, p_def))
            print(f"[SEED] Created Patient: {u.name} (ID: {pat.id}, Email: {u.email})")

            # Seed 7-day longitudinal measurements
            for m in p_def["measurements"]:
                ts = now - timedelta(days=m["day_offset"])
                hm = HealthMeasurement(
                    patient_id=pat.id,
                    timestamp=ts,
                    heart_rate=m["hr"],
                    systolic_bp=m["sbp"],
                    diastolic_bp=m["dbp"],
                    glucose=m["gluc"],
                    spo2=m["spo2"],
                    temperature=m["temp"],
                    weight=m["wt"]
                )
                db.add(hm)
            db.commit()

        # 3. Generate Initial ML Predictions & Smart Alerts
        print("\n[SEED] Running initial Multi-Disease ML predictions and SHAP explainability...")
        diseases = ["cardiovascular", "diabetes", "kidney", "liver"]

        for pat, p_def in created_patients:
            for d in diseases:
                res = execute_disease_prediction(d, pat.id, None, db)
                print(
                    f"  -> Patient #{pat.id} ({p_def['name']}) | Disease: {d:<14} | "
                    f"Risk: {res['risk_probability']:<5.1f}% ({res['risk_level']:<6}) | "
                    f"Alert: {res['alert']['severity']}"
                )

        print("\n" + "=" * 70)
        print("DATABASE SEEDING COMPLETED SUCCESSFULLY!")
        print("Demo Credentials:")
        print("  Doctor:  doctor@pt028.com / doctor123")
        print("  Patient: rahul@pt028.com  / patient123 (Flagship Viva Patient: Rahul Sharma)")
        print("=" * 70)

    except Exception as e:
        db.rollback()
        print(f"[ERROR] Seeding failed: {e}")
        raise e
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
