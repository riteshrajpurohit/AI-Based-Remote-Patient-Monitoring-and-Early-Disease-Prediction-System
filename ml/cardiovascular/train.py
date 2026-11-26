"""
Training script for Cardiovascular Disease prediction.
Compares Logistic Regression, Random Forest, and XGBoost with stratified 80/20 split.
Saves metrics to ml/cardiovascular/metrics.json and best model artifacts to ml/cardiovascular/.
"""

import os
import sys

# Ensure project root in sys.path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ml.common import train_and_evaluate_disease


def train():
    data_path = os.path.join(BASE_DIR, "data/processed/cardiovascular_clean.csv")
    output_dir = os.path.join(BASE_DIR, "ml/cardiovascular")
    return train_and_evaluate_disease(
        data_path=data_path,
        target_col="cardio",
        disease_name="cardiovascular",
        output_dir=output_dir,
        random_state=42
    )


if __name__ == "__main__":
    train()
