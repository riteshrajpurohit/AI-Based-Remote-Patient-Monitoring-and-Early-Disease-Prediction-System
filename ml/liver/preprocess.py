"""
Preprocessing pipeline for Indian Liver Patient Records dataset.
Task 2 Requirements:
- Impute missing 'Albumin_and_Globulin_Ratio' with median.
- Encode 'Gender' (Male=1, Female=0).
- Map target 'Dataset' from (1, 2) to binary (1=disease, 0=no disease).
- Save to data/processed/liver_clean.csv.
"""

import os
import pandas as pd


def preprocess_liver(
    input_path: str = "data/raw/liver.csv",
    output_path: str = "data/processed/liver_clean.csv"
) -> pd.DataFrame:
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Input file not found: {input_path}")

    df = pd.read_csv(input_path)
    print(f"[Liver] Initial rows: {len(df)}")

    # Impute missing Albumin_and_Globulin_Ratio with median
    if "Albumin_and_Globulin_Ratio" in df.columns:
        ag_median = df["Albumin_and_Globulin_Ratio"].median()
        null_count = df["Albumin_and_Globulin_Ratio"].isnull().sum()
        df["Albumin_and_Globulin_Ratio"] = df["Albumin_and_Globulin_Ratio"].fillna(ag_median)
        print(f"[Liver] Imputed {null_count} nulls in Albumin_and_Globulin_Ratio with median: {ag_median:.2f}")

    # Encode Gender: Male=1, Female=0
    if "Gender" in df.columns:
        df["Gender"] = df["Gender"].astype(str).str.strip().map({"Male": 1, "Female": 0}).fillna(0).astype(int)

    # Map target Dataset: 1=disease, 2=no disease -> 1=1, 2=0
    if "Dataset" in df.columns:
        df["Dataset"] = df["Dataset"].map({1: 1, 2: 0}).astype(int)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"[Liver] Clean dataset saved to {output_path}")
    return df


if __name__ == "__main__":
    preprocess_liver()
