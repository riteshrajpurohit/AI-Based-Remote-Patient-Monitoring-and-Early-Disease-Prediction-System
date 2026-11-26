"""
Training script for Diabetes (Pima Indians) prediction.
Compares Logistic Regression, Random Forest, and XGBoost with stratified 80/20 split.
Saves metrics to ml/diabetes/metrics.json and best model artifacts to ml/diabetes/.
"""

import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ml.common import train_and_evaluate_disease


def train():
    data_path = os.path.join(BASE_DIR, "data/processed/diabetes_clean.csv")
    output_dir = os.path.join(BASE_DIR, "ml/diabetes")
    return train_and_evaluate_disease(
        data_path=data_path,
        target_col="Outcome",
        disease_name="diabetes",
        output_dir=output_dir,
        random_state=42
    )


if __name__ == "__main__":
    train()
