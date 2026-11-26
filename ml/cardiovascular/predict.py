"""
Inference & Explainability module for Cardiovascular Disease prediction.
Implements predict_cardiovascular(patient_data: dict) returning:
- risk_probability (0-100%)
- risk_level (LOW/MEDIUM/HIGH)
- top 5 SHAP feature contributions (feature, impact, direction)
"""

import os
import sys
import json
from typing import Dict, Any

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ml.common import predict_patient_risk

MODEL_DIR = os.path.abspath(os.path.dirname(__file__))


def predict_cardiovascular(patient_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Predicts cardiovascular disease risk and computes top 5 SHAP feature explanations.

    Expected patient keys (defaults used if omitted):
    - age: int (years, e.g. 52)
    - gender: int (1: female, 2: male)
    - height: float (cm, e.g. 165)
    - weight: float (kg, e.g. 78.0)
    - ap_hi: int (systolic BP, e.g. 140)
    - ap_lo: int (diastolic BP, e.g. 90)
    - cholesterol: int (1: normal, 2: above normal, 3: well above normal)
    - gluc: int (1: normal, 2: above normal, 3: well above normal)
    - smoke: int (0 or 1)
    - alco: int (0 or 1)
    - active: int (0 or 1)
    - bmi: optional float (auto-computed from height/weight if omitted)
    """
    return predict_patient_risk(
        patient_data=patient_data,
        model_dir=MODEL_DIR,
        disease_name="cardiovascular"
    )


# Alias
predict = predict_cardiovascular


if __name__ == "__main__":
    sample_patient = {
        "age": 55,
        "gender": 2,
        "height": 172,
        "weight": 86.0,
        "ap_hi": 145,
        "ap_lo": 92,
        "cholesterol": 2,
        "gluc": 1,
        "smoke": 1,
        "alco": 0,
        "active": 0
    }
    print("Testing Cardiovascular Prediction with sample patient:")
    result = predict_cardiovascular(sample_patient)
    print(json.dumps(result, indent=2))
