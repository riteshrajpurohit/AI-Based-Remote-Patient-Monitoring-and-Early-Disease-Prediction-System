"""
Preprocessing pipeline for Diabetes dataset (Pima Indians).
Task 2 Requirements:
- Replace impossible 0s in Glucose, BloodPressure, SkinThickness, Insulin, BMI with median imputation.
- Save to data/processed/diabetes_clean.csv.
"""

import os
import pandas as pd
import numpy as np


def preprocess_diabetes(
    input_path: str = "data/raw/diabetes.csv",
    output_path: str = "data/processed/diabetes_clean.csv"
) -> pd.DataFrame:
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Input file not found: {input_path}")

    df = pd.read_csv(input_path)
    print(f"[Diabetes] Initial rows: {len(df)}")

    zero_impute_cols = ["Glucose", "BloodPressure", "SkinThickness", "Insulin", "BMI"]
    for col in zero_impute_cols:
        if col in df.columns:
            non_zero_median = df.loc[df[col] > 0, col].median()
            zero_count = (df[col] == 0).sum()
            df[col] = df[col].replace(0, non_zero_median)
            print(f"[Diabetes] Imputed {zero_count} zero values in '{col}' with median: {non_zero_median:.2f}")

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"[Diabetes] Clean dataset saved to {output_path}")
    return df


if __name__ == "__main__":
    preprocess_diabetes()
