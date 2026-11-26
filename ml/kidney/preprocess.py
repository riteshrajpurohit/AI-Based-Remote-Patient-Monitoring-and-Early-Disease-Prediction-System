"""
Preprocessing pipeline for Chronic Kidney Disease (CKD) dataset.
Task 2 Requirements:
- Drop 'id'.
- Strip whitespace/typos (e.g. '\t?', 'ckd\t', '\tno', '\tyes').
- Impute numeric missing values with median and categoricals with mode.
- Encode categoricals cleanly.
- Map target to binary (1=ckd, 0=notckd).
- Save to data/processed/kidney_clean.csv.
"""

import os
import pandas as pd
import numpy as np


def preprocess_kidney(
    input_path: str = "data/raw/kidney.csv",
    output_path: str = "data/processed/kidney_clean.csv"
) -> pd.DataFrame:
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Input file not found: {input_path}")

    df = pd.read_csv(input_path)
    print(f"[Kidney] Initial rows: {len(df)}")

    # Drop id
    if "id" in df.columns:
        df = df.drop(columns=["id"])

    # Strip whitespace & clean typo tokens in string columns
    for col in df.columns:
        if df[col].dtype == object or str(df[col].dtype) == "str":
            df[col] = df[col].astype(str).str.strip()
            df[col] = df[col].replace(["nan", "<NA>", "None", "?", "\t?", ""], np.nan)

    # Convert numeric columns that were parsed as object due to typos
    for col in ["pcv", "wc", "rc"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Clean target column
    if "classification" in df.columns:
        df["classification"] = df["classification"].replace({
            "ckd": 1,
            "ckd\t": 1,
            "notckd": 0
        }).astype(int)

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

    # Impute categoricals with mode and map
    for col, mapping in categorical_mappings.items():
        if col in df.columns:
            mode_val = df[col].mode().dropna()
            fill_val = mode_val.iloc[0] if not mode_val.empty else list(mapping.keys())[0]
            df[col] = df[col].fillna(fill_val)
            df[col] = df[col].map(mapping).fillna(0).astype(int)

    # Impute numeric features with median
    numeric_cols = [
        col for col in df.columns
        if col not in categorical_mappings and col != "classification"
    ]
    for col in numeric_cols:
        med_val = df[col].median()
        df[col] = df[col].fillna(med_val)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"[Kidney] Clean dataset saved to {output_path}")
    return df


if __name__ == "__main__":
    preprocess_kidney()
