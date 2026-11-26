"""
Root Prediction and Explainability Interface for PT028.
Routes patient feature dicts to any of the 4 disease prediction models:
- 'cardiovascular'
- 'diabetes'
- 'kidney'
- 'liver'

Returns:
- risk_probability (0-100%)
- risk_level (LOW/MEDIUM/HIGH)
- top 5 SHAP feature contributions (feature, impact, direction)
"""

import os
import sys
import json
from typing import Dict, Any

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ml.cardiovascular.predict import predict_cardiovascular
from ml.diabetes.predict import predict_diabetes
from ml.kidney.predict import predict_kidney
from ml.liver.predict import predict_liver


DISPATCHER = {
    "cardiovascular": predict_cardiovascular,
    "cardio": predict_cardiovascular,
    "diabetes": predict_diabetes,
    "kidney": predict_kidney,
    "ckd": predict_kidney,
    "liver": predict_liver
}


def predict(disease: str, patient_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Unified prediction router for PT028 disease models.
    """
    key = disease.strip().lower()
    if key not in DISPATCHER:
        raise ValueError(f"Unknown disease: {disease}. Supported: {list(DISPATCHER.keys())}")
    return DISPATCHER[key](patient_data)


if __name__ == "__main__":
    print("=" * 70)
    print("Testing Unified Prediction Interface with Sample Patients")
    print("=" * 70)

    samples = {
        "cardiovascular": {
            "age": 55, "gender": 2, "height": 172, "weight": 88.0,
            "ap_hi": 150, "ap_lo": 95, "cholesterol": 2, "gluc": 1,
            "smoke": 1, "alco": 0, "active": 0
        },
        "diabetes": {
            "Pregnancies": 4, "Glucose": 165.0, "BloodPressure": 86.0,
            "SkinThickness": 32.0, "Insulin": 180.0, "BMI": 35.8,
            "DiabetesPedigreeFunction": 0.62, "Age": 50
        },
        "kidney": {
            "age": 62.0, "bp": 90.0, "sg": 1.010, "al": 3.0, "su": 1.0,
            "rbc": "abnormal", "pc": "abnormal", "pcc": "present", "ba": "present",
            "bgr": 165.0, "bu": 75.0, "sc": 3.2, "sod": 130.0, "pot": 5.2,
            "hemo": 9.4, "pcv": 28.0, "wc": 11000.0, "rc": 3.2,
            "htn": "yes", "dm": "yes", "cad": "yes", "appet": "poor",
            "pe": "yes", "ane": "yes"
        },
        "liver": {
            "Age": 55, "Gender": "Male", "Total_Bilirubin": 3.5,
            "Direct_Bilirubin": 1.8, "Alkaline_Phosphotase": 340.0,
            "Alamine_Aminotransferase": 85.0, "Aspartate_Aminotransferase": 110.0,
            "Total_Protiens": 6.2, "Albumin": 2.8, "Albumin_and_Globulin_Ratio": 0.75
        }
    }

    for dis, pat in samples.items():
        print(f"\n--- {dis.upper()} ---")
        res = predict(dis, pat)
        print(f"Risk Probability: {res['risk_probability']}% ({res['risk_level']})")
        print("Top 5 SHAP Contributing Factors:")
        for feat in res["top_features"]:
            print(f"  * {feat['feature']:<25}: impact={feat['impact']:.4f} ({feat['direction']})")
