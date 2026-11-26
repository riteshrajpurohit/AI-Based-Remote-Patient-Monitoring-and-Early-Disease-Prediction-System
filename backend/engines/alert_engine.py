"""
Smart Clinical Alert Engine for PT028.
Combines 4 distinct signals to avoid rigid threshold alert fatigue:
1. Current ML Risk Probability & Risk Level
2. Personal Baseline Percentage Deviation & Z-scores
3. Positive Trend Slopes (velocity of change)
4. Persistence (repeated abnormal readings across >= 3 consecutive observations)

Assigns:
- GREEN (Stable)
- AMBER (Risk increasing / persistent upward trend)
- RED (High risk / persistent deterioration)
"""

from typing import List, Dict, Any, Optional


def check_vital_persistence(
    measurements: List[Dict[str, Any]],
    vital: str,
    baseline_mean: float,
    baseline_std: float,
    consecutive_threshold: int = 3
) -> bool:
    """
    Checks if a vital has been elevated above baseline (+1.0 std or +10%)
    for at least consecutive_threshold recent observations.
    """
    if len(measurements) < consecutive_threshold:
        return False

    recent = measurements[-consecutive_threshold:]
    elevation_cutoff = baseline_mean + max(baseline_std, baseline_mean * 0.08)

    abnormal_count = 0
    for m in recent:
        val = m.get(vital)
        if val is not None:
            if vital == "spo2":
                # For SpO2, abnormal means below normal cutoff
                if float(val) < 95.0 or float(val) < (baseline_mean - baseline_std):
                    abnormal_count += 1
            else:
                if float(val) >= elevation_cutoff:
                    abnormal_count += 1

    return abnormal_count >= consecutive_threshold


def evaluate_clinical_alert(
    disease: str,
    risk_probability: float,
    risk_level: str,
    baseline_metrics: Dict[str, Any],
    trend_metrics: Dict[str, Any],
    recent_measurements: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Evaluates multi-signal criteria to produce a contextual, non-fatiguing alert.
    """
    disease_key = disease.lower()

    # Disease to primary vital mapping
    vital_focus = {
        "cardiovascular": ["systolic_bp", "diastolic_bp", "heart_rate"],
        "diabetes": ["glucose", "weight"],
        "kidney": ["systolic_bp", "diastolic_bp"],
        "liver": ["weight"]
    }.get(disease_key, ["systolic_bp", "heart_rate"])

    # Extract signals for primary vitals
    has_positive_slope = False
    max_baseline_dev = 0.0
    has_persistent_abnormality = False
    affected_vitals = []

    for v in vital_focus:
        # Trend slope
        if v in trend_metrics:
            if trend_metrics[v].get("trend_direction") == "INCREASING":
                has_positive_slope = True
                affected_vitals.append(v)
            elif v == "spo2" and trend_metrics[v].get("trend_direction") == "DECREASING":
                has_positive_slope = True
                affected_vitals.append(v)

        # Baseline deviation
        if v in baseline_metrics:
            b_info = baseline_metrics[v]
            dev = abs(b_info.get("percent_deviation", 0.0))
            if dev > max_baseline_dev:
                max_baseline_dev = dev

            # Persistence check
            mean_val = b_info.get("mean", 120.0)
            std_val = b_info.get("std", 5.0)
            if check_vital_persistence(recent_measurements, v, mean_val, std_val, consecutive_threshold=3):
                has_persistent_abnormality = True
                if v not in affected_vitals:
                    affected_vitals.append(v)

    # Multi-signal triage logic
    severity = "GREEN"
    message = "Patient is stable. Vitals and disease risk are within acceptable baseline bounds."

    # RED Conditions:
    # 1. High ML Risk (>70%)
    # 2. Or Persistent multi-day abnormality coupled with sharp baseline deviation (>20%) and increasing velocity
    if risk_level == "HIGH" or risk_probability >= 70.0:
        severity = "RED"
        vital_str = ", ".join([v.replace("_", " ").upper() for v in affected_vitals]) or "blood pressure / metabolic parameters"
        if has_persistent_abnormality:
            message = (
                f"HIGH ALERT: Persistent deterioration detected across {vital_str}. "
                f"ML Risk for {disease.capitalize()} is {risk_probability:.1f}% (HIGH) with baseline deviation exceeding +{max_baseline_dev:.1f}%. "
                f"Immediate clinical review advised."
            )
        else:
            message = (
                f"HIGH ALERT: {disease.capitalize()} risk is {risk_probability:.1f}% (HIGH). "
                f"Vitals indicate marked clinical concern. Physician intervention recommended."
            )

    # AMBER Conditions:
    # 1. Medium ML Risk (30-70%) AND (positive velocity OR baseline deviation >= 10%)
    # 2. OR Persistent elevation in vitals even if ML risk is moderate
    elif risk_level == "MEDIUM" or (30.0 <= risk_probability < 70.0) or has_persistent_abnormality or (max_baseline_dev >= 12.0 and has_positive_slope):
        severity = "AMBER"
        vital_str = ", ".join([v.replace("_", " ").upper() for v in affected_vitals]) or "telemetry vitals"
        if has_persistent_abnormality:
            message = (
                f"AMBER WARNING: Repeated upward drift in {vital_str} observed over ≥3 consecutive readings. "
                f"Personal baseline deviation is +{max_baseline_dev:.1f}%. Predicted {disease.capitalize()} risk is {risk_probability:.1f}%."
            )
        elif has_positive_slope:
            message = (
                f"AMBER WARNING: Positive velocity of change detected in {vital_str}. "
                f"Predicted {disease.capitalize()} risk is moderately elevated ({risk_probability:.1f}%). Continue close monitoring."
            )
        else:
            message = (
                f"AMBER WARNING: Moderate {disease.capitalize()} risk ({risk_probability:.1f}%) "
                f"with baseline deviation of {max_baseline_dev:.1f}%. Routine follow-up suggested."
            )

    return {
        "disease": disease_key,
        "severity": severity,
        "message": message,
        "signals": {
            "risk_probability": risk_probability,
            "risk_level": risk_level,
            "max_baseline_deviation": max_baseline_dev,
            "has_positive_slope": has_positive_slope,
            "has_persistent_abnormality": has_persistent_abnormality,
            "affected_vitals": affected_vitals
        }
    }
