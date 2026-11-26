"""
Inference & Explainability module for Diabetes prediction.
Implements predict_diabetes(patient_data: dict) returning:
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


def predict_diabetes(patient_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Predicts diabetes risk and computes top 5 SHAP feature explanations.

    Expected patient keys:
    - Pregnancies: int (e.g. 2)
    - Glucose: float (e.g. 145.0)
    - BloodPressure: float (e.g. 82.0)
    - SkinThickness: float (e.g. 30.0)
    - Insulin: float (e.g. 130.0)
    - BMI: float (e.g. 33.5)
    - DiabetesPedigreeFunction: float (e.g. 0.65)
    - Age: int (e.g. 45)
    """
    return predict_patient_risk(
        patient_data=patient_data,
        model_dir=MODEL_DIR,
        disease_name="diabetes"
    )


# Alias
predict = predict_diabetes


if __name__ == "__main__":
    sample_patient = {
        "Pregnancies": 3,
        "Glucose": 158.0,
        "BloodPressure": 88.0,
        "SkinThickness": 32.0,
        "Insulin": 175.0,
        "BMI": 34.2,
        "DiabetesPedigreeFunction": 0.587,
        "Age": 48
    }
    print("Testing Diabetes Prediction with sample patient:")
    result = predict_diabetes(sample_patient)
    print(json.dumps(result, indent=2))
