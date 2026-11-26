"""
Training script for Indian Liver Patient Records prediction.
Compares Logistic Regression, Random Forest, and XGBoost with stratified 80/20 split.
Saves metrics to ml/liver/metrics.json and best model artifacts to ml/liver/.
"""

import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ml.common import train_and_evaluate_disease


def train():
    data_path = os.path.join(BASE_DIR, "data/processed/liver_clean.csv")
    output_dir = os.path.join(BASE_DIR, "ml/liver")

    categorical_mappings = {
        "Gender": {"Male": 1, "Female": 0, "m": 1, "f": 0}
    }

    return train_and_evaluate_disease(
        data_path=data_path,
        target_col="Dataset",
        disease_name="liver",
        output_dir=output_dir,
        categorical_mappings=categorical_mappings,
        random_state=42
    )


if __name__ == "__main__":
    train()
