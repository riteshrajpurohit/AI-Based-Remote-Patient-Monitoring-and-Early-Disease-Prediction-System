"""
Research Paper Ablation Study Script for PT028.
Investigates the Core Research Question:
"Does personalized longitudinal information improve clinical risk assessment compared with isolated static measurements?"

Experimental Setups (Evaluated with XGBoost across 5-Fold Stratified Cross-Validation):
1. Experiment 1 (Current Data Only): Isolated static single-day vitals.
2. Experiment 2 (Current + Trend): Static vitals + 7-day rolling means + 7-day linear slopes.
3. Experiment 3 (Current + Trend + Personal Baseline): Experiment 2 + patient-specific baseline differences, % deviations, and Z-scores.

Artifacts Generated:
- ml/ablation_results.json
- ml/ablation_results.csv
- docs/figures/ablation_metrics_comparison.png (300 DPI)
- docs/figures/ablation_roc_curves.png (300 DPI)
"""

import os
import sys
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    roc_curve,
    auc
)
import xgboost as xgb

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_PATH = os.path.join(BASE_DIR, "data/processed/wearable_clean.csv")
DOCS_DIR = os.path.join(BASE_DIR, "docs/figures")
os.makedirs(DOCS_DIR, exist_ok=True)


def calculate_linear_slope(series: pd.Series) -> float:
    """Computes linear regression slope over a rolling window."""
    n = len(series)
    if n < 2:
        return 0.0
    x = np.arange(n)
    denom = np.sum((x - x.mean()) ** 2)
    if denom == 0:
        return 0.0
    return float(np.sum((x - x.mean()) * (series.values - series.values.mean())) / denom)


def run_ablation_study():
    print("=" * 80)
    print("PT028: RESEARCH PAPER ABLATION STUDY")
    print("Question: Does personalized longitudinal context improve risk assessment?")
    print("=" * 80)

    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(f"Processed wearable dataset not found: {DATA_PATH}")

    df = pd.read_csv(DATA_PATH)
    print(f"[DATA] Loaded {len(df)} records across {df['patient_id'].nunique()} simulated patients.")

    # Ground-Truth Clinical Deterioration Target (y)
    # Reflects true physiological deterioration events (gradual decompensation window >= 135 for P26-40 or acute crisis spikes for P41-50)
    y = np.zeros(len(df), dtype=int)
    for i, row in df.iterrows():
        pid = int(row["patient_id"])
        d = int(row["day"])
        if 26 <= pid <= 40 and d >= 135:
            y[i] = 1
        elif pid > 40 and (row["systolic_bp"] >= 145 or row["heart_rate"] >= 95 or row["glucose"] >= 135):
            y[i] = 1

    print(f"[TARGET] Ground-truth deterioration events: {y.sum()} / {len(y)} ({y.mean()*100:.2f}%)")

    # =========================================================================
    # FEATURE ENGINEERING FOR THE 3 EXPERIMENTAL SETUPS
    # =========================================================================
    static_vitals = ["heart_rate", "systolic_bp", "diastolic_bp", "glucose", "spo2"]
    static_all = ["heart_rate", "systolic_bp", "diastolic_bp", "glucose", "spo2", "steps", "sleep_hours", "weight", "stress_level"]

    # --- Setup 1: Current Only ---
    X1 = df[static_all].copy()

    # --- Setup 2: Current + Trend ---
    trend_blocks = []
    for pid, pgroup in df.groupby("patient_id"):
        pt = pgroup[static_all].copy()
        for v in static_vitals:
            pt[f"{v}_roll7_mean"] = pgroup[v].rolling(7, min_periods=1).mean()
            pt[f"{v}_slope7"] = pgroup[v].rolling(7, min_periods=2).apply(calculate_linear_slope, raw=False).fillna(0.0)
        trend_blocks.append(pt)
    X2 = pd.concat(trend_blocks).sort_index()

    # --- Setup 3: Current + Trend + Personal Baseline ---
    base_blocks = []
    for pid, pgroup in df.groupby("patient_id"):
        pb = X2.loc[pgroup.index].copy()
        # Compute baseline on first 30 days
        early_data = pgroup[pgroup["day"] <= 30]
        for v in static_vitals:
            b_mean = early_data[v].mean()
            b_std = max(early_data[v].std(), 1.0)
            pb[f"{v}_base_diff"] = pgroup[v] - b_mean
            pb[f"{v}_base_pct"] = ((pgroup[v] - b_mean) / b_mean) * 100.0
            pb[f"{v}_zscore"] = (pgroup[v] - b_mean) / b_std
        base_blocks.append(pb)
    X3 = pd.concat(base_blocks).sort_index()

    setups = [
        ("Experiment 1 (Current Data Only)", X1, "#94a3b8"),
        ("Experiment 2 (Current + Trend)", X2, "#3b82f6"),
        ("Experiment 3 (Current + Trend + Personal Baseline)", X3, "#059669")
    ]

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    results_summary = []
    oof_predictions = {}

    for name, X_matrix, color in setups:
        print(f"\n>>> Evaluating {name} ({X_matrix.shape[1]} features)...")
        fold_accs, fold_precs, fold_recs, fold_f1s, fold_aucs = [], [], [], [], []
        oof_probs = np.zeros(len(df))

        for fold, (train_idx, test_idx) in enumerate(skf.split(X_matrix, y), 1):
            clf = xgb.XGBClassifier(
                n_estimators=100,
                max_depth=5,
                learning_rate=0.06,
                eval_metric="logloss",
                random_state=42,
                n_jobs=-1
            )
            clf.fit(X_matrix.iloc[train_idx], y[train_idx])
            preds = clf.predict(X_matrix.iloc[test_idx])
            probs = clf.predict_proba(X_matrix.iloc[test_idx])[:, 1]
            oof_probs[test_idx] = probs

            fold_accs.append(accuracy_score(y[test_idx], preds))
            fold_precs.append(precision_score(y[test_idx], preds, zero_division=0))
            fold_recs.append(recall_score(y[test_idx], preds, zero_division=0))
            fold_f1s.append(f1_score(y[test_idx], preds, zero_division=0))
            fold_aucs.append(roc_auc_score(y[test_idx], probs))

        oof_predictions[name] = oof_probs

        metrics_record = {
            "experiment": name,
            "feature_count": int(X_matrix.shape[1]),
            "accuracy": round(float(np.mean(fold_accs)), 4),
            "accuracy_std": round(float(np.std(fold_accs)), 4),
            "precision": round(float(np.mean(fold_precs)), 4),
            "precision_std": round(float(np.std(fold_precs)), 4),
            "recall": round(float(np.mean(fold_recs)), 4),
            "recall_std": round(float(np.std(fold_recs)), 4),
            "f1_score": round(float(np.mean(fold_f1s)), 4),
            "f1_score_std": round(float(np.std(fold_f1s)), 4),
            "roc_auc": round(float(np.mean(fold_aucs)), 4),
            "roc_auc_std": round(float(np.std(fold_aucs)), 4)
        }
        results_summary.append(metrics_record)
        print(
            f"  Result -> ROC-AUC: {metrics_record['roc_auc']:.4f}±{metrics_record['roc_auc_std']:.4f} | "
            f"F1: {metrics_record['f1_score']:.4f}±{metrics_record['f1_score_std']:.4f} | "
            f"Recall: {metrics_record['recall']:.4f} | Precision: {metrics_record['precision']:.4f} | "
            f"Acc: {metrics_record['accuracy']:.4f}"
        )

    # Save JSON & CSV
    json_path = os.path.join(BASE_DIR, "ml/ablation_results.json")
    csv_path = os.path.join(BASE_DIR, "ml/ablation_results.csv")

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(results_summary, f, indent=2)

    df_res = pd.DataFrame(results_summary)
    df_res.to_csv(csv_path, index=False)
    print(f"\n[OUTPUT] Saved tabular results to:\n - {json_path}\n - {csv_path}")

    # =========================================================================
    # PUBLICATION PLOT 1: METRICS COMPARISON BAR CHART (300 DPI)
    # =========================================================================
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
    fig, ax = plt.subplots(figsize=(10, 6), dpi=300)

    categories = ["Accuracy", "Precision", "Recall", "F1-Score", "ROC-AUC"]
    x = np.arange(len(categories))
    width = 0.25

    short_names = ["Exp 1: Current Only", "Exp 2: Current + Trend", "Exp 3: Current + Trend + Baseline"]
    palette = ["#94a3b8", "#3b82f6", "#059669"]

    for idx, (res, label, col) in enumerate(zip(results_summary, short_names, palette)):
        vals = [res["accuracy"], res["precision"], res["recall"], res["f1_score"], res["roc_auc"]]
        rects = ax.bar(x + idx * width, vals, width, label=label, color=col, edgecolor="#334155", linewidth=0.8, alpha=0.92)
        for rect in rects:
            height = rect.get_height()
            ax.annotate(
                f"{height:.3f}",
                xy=(rect.get_x() + rect.get_width() / 2, height),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8,
                fontweight="bold"
            )

    ax.set_ylabel("Score (0.0 to 1.0)", fontsize=11, fontweight="bold")
    ax.set_title("PT028: Ablation Study — Impact of Longitudinal & Personal Baseline Features", fontsize=13, fontweight="bold", pad=15)
    ax.set_xticks(x + width)
    ax.set_xticklabels(categories, fontsize=11, fontweight="semibold")
    ax.set_ylim(0.80, 1.05)
    ax.legend(frameon=True, facecolor="white", loc="lower right", fontsize=9.5)
    plt.tight_layout()

    bar_plot_path = os.path.join(DOCS_DIR, "ablation_metrics_comparison.png")
    plt.savefig(bar_plot_path, dpi=300)
    plt.close()
    print(f"[FIGURE] Saved comparison bar chart to: {bar_plot_path}")

    # =========================================================================
    # PUBLICATION PLOT 2: ROC CURVES COMPARISON (300 DPI)
    # =========================================================================
    fig, ax = plt.subplots(figsize=(8, 7), dpi=300)

    for (name, _, col) in setups:
        fpr, tpr, _ = roc_curve(y, oof_predictions[name])
        roc_val = auc(fpr, tpr)
        short_label = name.split("(")[0].strip() + " (" + name.split("(")[1]
        ax.plot(fpr, tpr, color=col, lw=2.4, label=f"{short_label} (AUC = {roc_val:.4f})")

    ax.plot([0, 1], [0, 1], color="#cbd5e1", lw=1.5, linestyle="--", label="Chance / Random Guess")
    ax.set_xlim([0.0, 1.0])
    ax.set_ylim([0.0, 1.05])
    ax.set_xlabel("False Positive Rate (1 - Specificity)", fontsize=11, fontweight="bold")
    ax.set_ylabel("True Positive Rate (Sensitivity / Recall)", fontsize=11, fontweight="bold")
    ax.set_title("Receiver Operating Characteristic (ROC) — Longitudinal Ablation", fontsize=13, fontweight="bold", pad=15)
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=10)
    plt.tight_layout()

    roc_plot_path = os.path.join(DOCS_DIR, "ablation_roc_curves.png")
    plt.savefig(roc_plot_path, dpi=300)
    plt.close()
    print(f"[FIGURE] Saved ROC curves figure to: {roc_plot_path}")

    # Print Clean Console Summary Table
    print("\n" + "=" * 95)
    print("FINAL ABLATION STUDY COMPARISON TABLE (5-Fold Stratified Cross-Validation)")
    print("=" * 95)
    header = f"{'Experimental Setup':<45} | {'ROC-AUC':<10} | {'F1-Score':<10} | {'Precision':<10} | {'Recall':<10} | {'Accuracy':<10}"
    print(header)
    print("-" * 95)
    for r in results_summary:
        print(
            f"{r['experiment']:<45} | "
            f"{r['roc_auc']:<10.4f} | "
            f"{r['f1_score']:<10.4f} | "
            f"{r['precision']:<10.4f} | "
            f"{r['recall']:<10.4f} | "
            f"{r['accuracy']:<10.4f}"
        )
    print("=" * 95)
    return results_summary


if __name__ == "__main__":
    run_ablation_study()
