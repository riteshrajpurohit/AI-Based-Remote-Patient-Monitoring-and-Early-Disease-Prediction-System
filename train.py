"""
Root Training Orchestrator for PT028.
Executes model training & evaluation across all 4 diseases:
1. Cardiovascular
2. Diabetes
3. Kidney (CKD)
4. Liver

Outputs comparison metrics, automatically saves best models and preprocessors,
and prints a summary table of the best model metrics.
"""

import os
import sys
import json

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ml.cardiovascular.train import train as train_cardiovascular
from ml.diabetes.train import train as train_diabetes
from ml.kidney.train import train as train_kidney
from ml.liver.train import train as train_liver


def run_all_training():
    print("=" * 80)
    print("PT028: MODEL TRAINING & EVALUATION PIPELINE")
    print("=" * 80)

    results = []

    print("\n>>> 1/4 CARDIOVASCULAR DISEASE")
    res_c = train_cardiovascular()
    results.append(res_c)

    print("\n>>> 2/4 DIABETES (PIMA INDIANS)")
    res_d = train_diabetes()
    results.append(res_d)

    print("\n>>> 3/4 CHRONIC KIDNEY DISEASE (CKD)")
    res_k = train_kidney()
    results.append(res_k)

    print("\n>>> 4/4 INDIAN LIVER PATIENT RECORDS")
    res_l = train_liver()
    results.append(res_l)

    print("\n" + "=" * 90)
    print("SUMMARY TABLE OF BEST MODEL METRICS FOR ALL 4 DISEASES")
    print("=" * 90)
    header = f"{'Disease':<18} | {'Best Model':<20} | {'ROC-AUC':<9} | {'Accuracy':<9} | {'F1-Score':<9} | {'Precision':<9} | {'Recall':<9}"
    print(header)
    print("-" * 90)

    for r in results:
        bm = r["best_metrics"]
        row = (
            f"{r['disease'].capitalize():<18} | "
            f"{r['best_model']:<20} | "
            f"{bm['roc_auc']:<9.4f} | "
            f"{bm['accuracy']:<9.4f} | "
            f"{bm['f1_score']:<9.4f} | "
            f"{bm['precision']:<9.4f} | "
            f"{bm['recall']:<9.4f}"
        )
        print(row)
    print("=" * 90)
    return results


if __name__ == "__main__":
    run_all_training()
