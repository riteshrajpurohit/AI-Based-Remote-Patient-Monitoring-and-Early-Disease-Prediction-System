"""
Explainable AI (XAI) Output Formatter for PT028.
Translates raw SHAP contribution vectors into two distinct consumption layers:
1. Patient-Friendly Natural Language Layer: empathetic, jargon-free explanations.
2. Clinician / Doctor Technical Layer: structured feature-impact data for interactive charts.
"""

from typing import List, Dict, Any


FEATURE_FRIENDLY_NAMES = {
    # Cardiovascular
    "ap_hi": "systolic blood pressure",
    "ap_lo": "diastolic blood pressure",
    "cholesterol": "cholesterol level",
    "gluc": "blood sugar level",
    "smoke": "smoking status",
    "alco": "alcohol consumption",
    "active": "physical activity level",
    "bmi": "body mass index (BMI)",
    "age": "age",
    "weight": "body weight",
    "height": "height",

    # Diabetes
    "Glucose": "fasting blood glucose",
    "BloodPressure": "blood pressure",
    "SkinThickness": "skin fold thickness",
    "Insulin": "circulating insulin",
    "BMI": "body mass index (BMI)",
    "DiabetesPedigreeFunction": "genetic predisposition score",
    "Pregnancies": "pregnancy history",
    "Age": "age",

    # Kidney
    "hemo": "hemoglobin level",
    "sg": "urine specific gravity",
    "al": "urine albumin",
    "sc": "serum creatinine",
    "htn": "hypertension status",
    "bgr": "blood glucose random",
    "bu": "blood urea",
    "sod": "serum sodium",
    "pot": "serum potassium",
    "pcv": "packed cell volume",
    "wc": "white blood cell count",
    "rc": "red blood cell count",
    "dm": "diabetes history",
    "appet": "appetite status",
    "pe": "pedal edema (swelling)",
    "ane": "anemia status",

    # Liver
    "Total_Bilirubin": "total bilirubin",
    "Direct_Bilirubin": "direct bilirubin",
    "Alkaline_Phosphotase": "alkaline phosphatase enzyme",
    "Alamine_Aminotransferase": "ALT liver enzyme",
    "Aspartate_Aminotransferase": "AST liver enzyme",
    "Total_Protiens": "total protein",
    "Albumin": "albumin level",
    "Albumin_and_Globulin_Ratio": "A/G ratio",
    "Gender": "gender"
}


def format_xai_output(
    disease: str,
    risk_level: str,
    raw_shap_features: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Produces dual-tier explainability:
    1. patient_explanation (plain text)
    2. doctor_technical (structured array for charts)
    """
    doctor_technical = []
    risk_increasing_factors = []
    risk_decreasing_factors = []

    total_impact = sum(abs(f["impact"]) for f in raw_shap_features) or 1.0

    for item in raw_shap_features:
        feat_raw = item["feature"]
        impact = float(item["impact"])
        direction = item["direction"]
        shap_val = float(item.get("shap_value", impact if direction == "increases risk" else -impact))

        friendly_name = FEATURE_FRIENDLY_NAMES.get(feat_raw, feat_raw.replace("_", " "))

        pct_contribution = round((abs(impact) / total_impact) * 100.0, 1)

        doctor_technical.append({
            "feature": feat_raw,
            "display_name": friendly_name.capitalize(),
            "impact": round(impact, 4),
            "shap_value": round(shap_val, 4),
            "direction": direction,
            "relative_importance_pct": pct_contribution
        })

        if direction == "increases risk":
            risk_increasing_factors.append(friendly_name)
        else:
            risk_decreasing_factors.append(friendly_name)

    # Compose natural language patient-friendly narrative
    disease_display = disease.replace("_", " ").title()

    if risk_increasing_factors:
        top_factors_str = ", ".join(risk_increasing_factors[:3])
        patient_text = f"Your predicted {disease_display} risk is mainly influenced by higher {top_factors_str}."
    else:
        patient_text = f"Your predicted {disease_display} risk appears stable across evaluated biometric markers."

    if risk_decreasing_factors:
        protective_str = ", ".join(risk_decreasing_factors[:2])
        patient_text += f" Meanwhile, favorable levels in {protective_str} help moderate your overall risk."

    if risk_level == "HIGH":
        patient_text += " Please review these findings with your attending physician."
    elif risk_level == "MEDIUM":
        patient_text += " Continuing a balanced lifestyle and routine checkups is recommended."

    return {
        "patient_explanation": patient_text,
        "doctor_technical": doctor_technical
    }
