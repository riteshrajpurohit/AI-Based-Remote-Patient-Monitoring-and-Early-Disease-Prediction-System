"""
Root Preprocessing Orchestrator for PT028.
Executes preprocessing across all 4 datasets:
- Cardiovascular -> data/processed/cardiovascular_clean.csv
- Diabetes -> data/processed/diabetes_clean.csv
- Kidney -> data/processed/kidney_clean.csv
- Liver -> data/processed/liver_clean.csv
"""

import os
import sys

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from ml.cardiovascular.preprocess import preprocess_cardiovascular
from ml.diabetes.preprocess import preprocess_diabetes
from ml.kidney.preprocess import preprocess_kidney
from ml.liver.preprocess import preprocess_liver


def run_all_preprocessing():
    print("=" * 60)
    print("Starting Preprocessing for All 4 Disease Datasets...")
    print("=" * 60)

    df_cardio = preprocess_cardiovascular()
    print("-" * 60)

    df_diabetes = preprocess_diabetes()
    print("-" * 60)

    df_kidney = preprocess_kidney()
    print("-" * 60)

    df_liver = preprocess_liver()
    print("=" * 60)

    print("PREPROCESSING COMPLETE!")
    print(f"1. Cardiovascular: {df_cardio.shape[0]} rows, {df_cardio.shape[1]} columns")
    print(f"2. Diabetes:       {df_diabetes.shape[0]} rows, {df_diabetes.shape[1]} columns")
    print(f"3. Kidney (CKD):   {df_kidney.shape[0]} rows, {df_kidney.shape[1]} columns")
    print(f"4. Liver:          {df_liver.shape[0]} rows, {df_liver.shape[1]} columns")
    print("=" * 60)


if __name__ == "__main__":
    run_all_preprocessing()
