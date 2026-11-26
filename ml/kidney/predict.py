"""
Inference & Explainability module for Chronic Kidney Disease (CKD) prediction.
Implements predict_kidney(patient_data: dict) returning:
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


def predict_kidney(patient_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Predicts chronic kidney disease risk and computes top 5 SHAP feature explanations.

    Accepts numeric and clean string categorical features (e.g. 'normal'/'abnormal', 'yes'/'no', 'good'/'poor'):
    - age, bp, sg, al, su, rbc, pc, pcc, ba, bgr, bu, sc, sod, pot, hemo, pcv, wc, rc, htn, dm, cad, appet, pe, ane
    """
    return predict_patient_risk(
        patient_data=patient_data,
        model_dir=MODEL_DIR,
        disease_name="kidney"
    )


# Alias
predict = predict_kidney


if __name__ == "__main__":
    sample_patient = {
        "age": 60.0,
        "bp": 90.0,
        "sg": 1.015,
        "al": 3.0,
        "su": 0.0,
        "rbc": "normal",
        "pc": "abnormal",
        "pcc": "present",
        "ba": "notpresent",
        "bgr": 140.0,
        "bu": 65.0,
        "sc": 2.4,
        "sod": 132.0,
        "pot": 4.8,
        "hemo": 10.2,
        "pcv": 30.0,
        "wc": 9500.0,
        "rc": 3.5,
        "htn": "yes",
        "dm": "yes",
        "cad": "no",
        "appet": "poor",
        "pe": "yes",
        "ane": "yes"
    }
    print("Testing Kidney Prediction with sample patient:")
    result = predict_kidney(sample_patient)
    print(json.dumps(result, indent=2))
