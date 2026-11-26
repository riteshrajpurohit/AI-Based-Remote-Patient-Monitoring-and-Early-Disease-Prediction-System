"""
Inference & Explainability module for Liver Disease prediction.
Implements predict_liver(patient_data: dict) returning:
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


def predict_liver(patient_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Predicts liver disease risk and computes top 5 SHAP feature explanations.

    Expected patient keys:
    - Age: int (e.g. 50)
    - Gender: int (1 for Male, 0 for Female) or str ('Male'/'Female')
    - Total_Bilirubin: float (e.g. 2.1)
    - Direct_Bilirubin: float (e.g. 1.0)
    - Alkaline_Phosphotase: float (e.g. 250.0)
    - Alamine_Aminotransferase: float (e.g. 45.0)
    - Aspartate_Aminotransferase: float (e.g. 60.0)
    - Total_Protiens: float (e.g. 6.8)
    - Albumin: float (e.g. 3.2)
    - Albumin_and_Globulin_Ratio: float (e.g. 0.85)
    """
    return predict_patient_risk(
        patient_data=patient_data,
        model_dir=MODEL_DIR,
        disease_name="liver"
    )


# Alias
predict = predict_liver


if __name__ == "__main__":
    sample_patient = {
        "Age": 58,
        "Gender": "Male",
        "Total_Bilirubin": 2.8,
        "Direct_Bilirubin": 1.4,
        "Alkaline_Phosphotase": 298.0,
        "Alamine_Aminotransferase": 68.0,
        "Aspartate_Aminotransferase": 85.0,
        "Total_Protiens": 6.4,
        "Albumin": 2.9,
        "Albumin_and_Globulin_Ratio": 0.8
    }
    print("Testing Liver Prediction with sample patient:")
    result = predict_liver(sample_patient)
    print(json.dumps(result, indent=2))
