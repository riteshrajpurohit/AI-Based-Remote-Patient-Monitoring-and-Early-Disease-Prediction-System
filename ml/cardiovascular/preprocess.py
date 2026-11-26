"""
Preprocessing pipeline for Cardiovascular Disease dataset.
Task 2 Requirements:
- Handle ';' or ',' delimiter automatically.
- Drop 'id'.
- Convert 'age' from days to years.
- Calculate 'bmi = weight / (height/100)^2'.
- Filter unrealistic BP outliers (ap_hi 60-250, ap_lo 40-150, ap_hi > ap_lo).
- Save to data/processed/cardiovascular_clean.csv.
"""

import os
import pandas as pd


def preprocess_cardiovascular(
    input_path: str = "data/raw/cardiovascular.csv",
    output_path: str = "data/processed/cardiovascular_clean.csv"
) -> pd.DataFrame:
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Input file not found: {input_path}")

    # Detect delimiter
    with open(input_path, "r", encoding="utf-8") as f:
        first_line = f.readline()
    sep = ";" if ";" in first_line else ","

    df = pd.read_csv(input_path, sep=sep)
    print(f"[Cardiovascular] Initial rows: {len(df)}")

    # Drop 'id'
    if "id" in df.columns:
        df = df.drop(columns=["id"])

    # Convert age from days to years
    df["age"] = (df["age"] / 365.25).round().astype(int)

    # Calculate BMI
    df["bmi"] = (df["weight"] / ((df["height"] / 100) ** 2)).round(2)

    # Filter BP outliers
    valid_bp = (
        (df["ap_hi"] >= 60) &
        (df["ap_hi"] <= 250) &
        (df["ap_lo"] >= 40) &
        (df["ap_lo"] <= 150) &
        (df["ap_hi"] > df["ap_lo"])
    )
    df = df[valid_bp].copy()
    print(f"[Cardiovascular] Cleaned rows after BP outlier filtering: {len(df)}")

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"[Cardiovascular] Clean dataset saved to {output_path}")
    return df


if __name__ == "__main__":
    preprocess_cardiovascular()
