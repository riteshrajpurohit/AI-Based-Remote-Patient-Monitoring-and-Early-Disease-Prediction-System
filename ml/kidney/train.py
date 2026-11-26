"""
Training script for Chronic Kidney Disease (CKD) prediction.
Compares Logistic Regression, Random Forest, and XGBoost with stratified 80/20 split.
Saves metrics to ml/kidney/metrics.json and best model artifacts to ml/kidney/.
"""

import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ml.common import train_and_evaluate_disease


def train():
    data_path = os.path.join(BASE_DIR, "data/processed/kidney_clean.csv")
    output_dir = os.path.join(BASE_DIR, "ml/kidney")

    categorical_mappings = {
        "rbc": {"normal": 1, "abnormal": 0},
        "pc": {"normal": 1, "abnormal": 0},
        "pcc": {"present": 1, "notpresent": 0},
        "ba": {"present": 1, "notpresent": 0},
        "htn": {"yes": 1, "no": 0},
        "dm": {"yes": 1, "no": 0},
        "cad": {"yes": 1, "no": 0},
        "appet": {"good": 1, "poor": 0},
        "pe": {"yes": 1, "no": 0},
        "ane": {"yes": 1, "no": 0}
    }

    return train_and_evaluate_disease(
        data_path=data_path,
        target_col="classification",
        disease_name="kidney",
        output_dir=output_dir,
        categorical_mappings=categorical_mappings,
        random_state=42
    )


if __name__ == "__main__":
    train()
