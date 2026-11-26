"""
Shared ML utilities for PT028: AI-Based Remote Patient Monitoring and Early Disease Prediction System.
Provides evaluation, preprocessing wrappers, model training, and SHAP explainability tools.
"""

import os
import json
import joblib
import numpy as np
import pandas as pd
from typing import Dict, Any, List, Tuple, Optional
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
import xgboost as xgb
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix
)
import shap


class DiseasePreprocessor:
    """Encapsulates scaling, feature order, default imputations, and mappings."""
    def __init__(
        self,
        feature_names: List[str],
        target_name: str,
        scaler: Any = None,
        scale_features: bool = False,
        default_medians: Optional[Dict[str, float]] = None,
        categorical_mappings: Optional[Dict[str, Dict[str, Any]]] = None
    ):
        self.feature_names = feature_names
        self.target_name = target_name
        self.scaler = scaler
        self.scale_features = scale_features
        self.default_medians = default_medians or {}
        self.categorical_mappings = categorical_mappings or {}

    def transform_dict(self, data: Dict[str, Any]) -> Tuple[pd.DataFrame, np.ndarray]:
        """
        Transforms a single patient input dictionary into formatted DataFrame and model input array.
        """
        input_copy = dict(data)

        # Auto-compute BMI if height and weight are provided but bmi is missing
        if "bmi" in self.feature_names and ("bmi" not in input_copy or input_copy["bmi"] is None):
            h = input_copy.get("height")
            w = input_copy.get("weight")
            if h is not None and w is not None and float(h) > 0:
                input_copy["bmi"] = round(float(w) / ((float(h) / 100.0) ** 2), 2)

        row = {}
        for feat in self.feature_names:
            if feat in input_copy and input_copy[feat] is not None:
                val = input_copy[feat]
                # Apply categorical mapping if present and value is string
                if feat in self.categorical_mappings and isinstance(val, str):
                    clean_str = val.strip().lower()
                    mapping = self.categorical_mappings[feat]
                    clean_mapping = {str(k).strip().lower(): v for k, v in mapping.items()}
                    val = clean_mapping.get(clean_str, val)
                try:
                    row[feat] = float(val)
                except (ValueError, TypeError):
                    row[feat] = self.default_medians.get(feat, 0.0)
            else:
                row[feat] = self.default_medians.get(feat, 0.0)

        df = pd.DataFrame([row], columns=self.feature_names)
        if self.scale_features and self.scaler is not None:
            arr = self.scaler.transform(df)
        else:
            arr = df.to_numpy()
        return df, arr


def evaluate_model(y_true, y_pred, y_prob) -> Dict[str, Any]:
    """Computes comprehensive evaluation metrics."""
    cm = confusion_matrix(y_true, y_pred).tolist()
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "confusion_matrix": cm
    }


def select_best_model(metrics: Dict[str, Dict[str, Any]]) -> str:
    """
    Selects the best performing model.
    Prefers XGBoost if its ROC-AUC is within 0.015 of the best ROC-AUC;
    otherwise selects strictly highest ROC-AUC.
    """
    best_name = max(metrics.keys(), key=lambda k: metrics[k]["roc_auc"])
    best_auc = metrics[best_name]["roc_auc"]

    if "XGBoost" in metrics:
        xgb_auc = metrics["XGBoost"]["roc_auc"]
        # If XGBoost is within 0.015 of highest or better, prefer XGBoost
        if (best_auc - xgb_auc) <= 0.015:
            return "XGBoost"

    return best_name


def compute_shap_contributions(
    explainer: Any,
    X_input: np.ndarray,
    feature_names: List[str],
    top_n: int = 5
) -> List[Dict[str, Any]]:
    """
    Extracts top N feature contributions from SHAP explainer for a single prediction.
    """
    sv = explainer.shap_values(X_input)

    # Normalize output format across SHAP versions and model types
    if isinstance(sv, list):
        # Binary classification list format [class 0, class 1]
        vals = sv[1][0] if len(sv) > 1 else sv[0][0]
    elif isinstance(sv, np.ndarray):
        if sv.ndim == 3:
            # (n_samples, n_features, n_classes)
            vals = sv[0, :, 1] if sv.shape[2] > 1 else sv[0, :, 0]
        elif sv.ndim == 2:
            vals = sv[0]
        else:
            vals = sv
    else:
        # shap.Explanation object
        if hasattr(sv, "values"):
            vals = sv.values[0]
            if vals.ndim == 2 and vals.shape[1] > 1:
                vals = vals[:, 1]
        else:
            vals = np.array(sv).flatten()

    contributions = []
    for feat_name, val in zip(feature_names, vals):
        v = float(val)
        contributions.append({
            "feature": feat_name,
            "impact": round(abs(v), 4),
            "shap_value": round(v, 4),
            "direction": "increases risk" if v > 0 else "decreases risk"
        })

    # Sort descending by impact magnitude
    contributions.sort(key=lambda x: x["impact"], reverse=True)
    return contributions[:top_n]


def determine_risk_level(probability_pct: float) -> str:
    """Returns clinical risk category based on percentage probability."""
    if probability_pct < 30.0:
        return "LOW"
    elif probability_pct < 70.0:
        return "MEDIUM"
    else:
        return "HIGH"


def train_and_evaluate_disease(
    data_path: str,
    target_col: str,
    disease_name: str,
    output_dir: str,
    categorical_mappings: Optional[Dict[str, Dict[str, Any]]] = None,
    random_state: int = 42
) -> Dict[str, Any]:
    """
    Trains and compares Logistic Regression, Random Forest, and XGBoost on a disease dataset.
    Saves metrics.json, model.pkl, preprocessor.pkl, and explainer.pkl.
    """
    if not os.path.exists(data_path):
        raise FileNotFoundError(f"Clean data not found: {data_path}")

    os.makedirs(output_dir, exist_ok=True)
    df = pd.read_csv(data_path)

    X = df.drop(columns=[target_col])
    y = df[target_col].astype(int)
    feature_names = X.columns.tolist()

    default_medians = {col: float(X[col].median()) for col in feature_names}

    # Stratified 80/20 train-test split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=random_state, stratify=y
    )

    # Fit StandardScaler
    scaler = StandardScaler().fit(X_train)
    X_train_scaled = scaler.transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # Define candidate models
    candidate_models = {
        "Logistic Regression": {
            "model": LogisticRegression(max_iter=1000, random_state=random_state),
            "use_scaler": True
        },
        "Random Forest": {
            "model": RandomForestClassifier(n_estimators=100, max_depth=8, random_state=random_state, n_jobs=-1),
            "use_scaler": False
        },
        "XGBoost": {
            "model": xgb.XGBClassifier(
                n_estimators=100,
                max_depth=4,
                learning_rate=0.08,
                eval_metric="logloss",
                random_state=random_state
            ),
            "use_scaler": False
        }
    }

    metrics = {}
    trained_clfs = {}

    print(f"[{disease_name.upper()}] Training and evaluating models...")
    for model_name, config in candidate_models.items():
        clf = config["model"]
        use_scaler = config["use_scaler"]

        X_tr = X_train_scaled if use_scaler else X_train
        X_te = X_test_scaled if use_scaler else X_test

        clf.fit(X_tr, y_train)
        y_pred = clf.predict(X_te)
        y_prob = clf.predict_proba(X_te)[:, 1]

        m = evaluate_model(y_test, y_pred, y_prob)
        metrics[model_name] = m
        trained_clfs[model_name] = clf

        print(
            f"  -> {model_name:20s}: ROC-AUC={m['roc_auc']:.4f}, "
            f"Acc={m['accuracy']:.4f}, F1={m['f1_score']:.4f}, "
            f"Prec={m['precision']:.4f}, Rec={m['recall']:.4f}"
        )

    # Save metrics.json
    metrics_file = os.path.join(output_dir, "metrics.json")
    with open(metrics_file, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    print(f"[{disease_name.upper()}] Comparison metrics saved to {metrics_file}")

    # Select best model
    best_model_name = select_best_model(metrics)
    best_clf = trained_clfs[best_model_name]
    best_config = candidate_models[best_model_name]
    use_scaler_for_best = best_config["use_scaler"]

    print(f"[{disease_name.upper()}] Selected Best Model: {best_model_name} (ROC-AUC={metrics[best_model_name]['roc_auc']:.4f})")

    # Build Preprocessor
    preprocessor = DiseasePreprocessor(
        feature_names=feature_names,
        target_name=target_col,
        scaler=scaler,
        scale_features=use_scaler_for_best,
        default_medians=default_medians,
        categorical_mappings=categorical_mappings or {}
    )

    # Build and fit SHAP Explainer
    print(f"[{disease_name.upper()}] Initializing SHAP Explainer for {best_model_name}...")
    if best_model_name in ["XGBoost", "Random Forest"]:
        explainer = shap.TreeExplainer(best_clf)
    else:
        # Linear model
        explainer = shap.LinearExplainer(best_clf, X_train_scaled)

    # Save model.pkl, preprocessor.pkl, explainer.pkl
    model_path = os.path.join(output_dir, "model.pkl")
    preproc_path = os.path.join(output_dir, "preprocessor.pkl")
    explainer_path = os.path.join(output_dir, "explainer.pkl")

    joblib.dump(best_clf, model_path)
    joblib.dump(preprocessor, preproc_path)
    joblib.dump(explainer, explainer_path)

    print(f"[{disease_name.upper()}] Model and artifacts successfully saved to {output_dir}")

    return {
        "disease": disease_name,
        "best_model": best_model_name,
        "metrics": metrics,
        "best_metrics": metrics[best_model_name],
        "feature_names": feature_names
    }


def predict_patient_risk(
    patient_data: Dict[str, Any],
    model_dir: str,
    disease_name: str
) -> Dict[str, Any]:
    """
    Loads model, preprocessor, and explainer to predict risk probability, risk level, and top 5 SHAP features.
    """
    model_path = os.path.join(model_dir, "model.pkl")
    preproc_path = os.path.join(model_dir, "preprocessor.pkl")
    explainer_path = os.path.join(model_dir, "explainer.pkl")

    if not os.path.exists(model_path) or not os.path.exists(preproc_path):
        raise FileNotFoundError(f"Model or preprocessor not found in {model_dir}. Please run train.py first.")

    model = joblib.load(model_path)
    preprocessor = joblib.load(preproc_path)
    explainer = joblib.load(explainer_path)

    # Transform input dict
    df_feat, X_arr = preprocessor.transform_dict(patient_data)

    # Predict risk probability
    probs = model.predict_proba(X_arr)[0]
    risk_prob = float(probs[1]) if len(probs) > 1 else float(probs[0])
    prob_pct = round(risk_prob * 100.0, 2)
    risk_level = determine_risk_level(prob_pct)

    # Compute top 5 SHAP contributions
    top_shap = compute_shap_contributions(
        explainer=explainer,
        X_input=X_arr,
        feature_names=preprocessor.feature_names,
        top_n=5
    )

    return {
        "disease": disease_name,
        "risk_probability": prob_pct,
        "risk_level": risk_level,
        "top_features": top_shap,
        "input_features": df_feat.iloc[0].to_dict()
    }
