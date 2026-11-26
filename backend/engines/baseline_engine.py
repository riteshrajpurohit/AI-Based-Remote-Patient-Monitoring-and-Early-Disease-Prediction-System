"""
Personal Baseline Engine for PT028.
Computes patient-specific statistical baselines (mean, std) for longitudinal vitals
and assesses real-time percentage deviation and z-scores against the patient's own history.
"""

from typing import List, Dict, Any, Optional
import numpy as np


TARGET_VITALS = ["heart_rate", "systolic_bp", "diastolic_bp", "glucose", "spo2"]

# Clinical minimum std fallbacks to avoid division by zero on low sample counts
MIN_STD_FALLBACKS = {
    "heart_rate": 3.0,
    "systolic_bp": 4.0,
    "diastolic_bp": 3.0,
    "glucose": 5.0,
    "spo2": 0.5
}


def compute_personal_baseline(
    measurements: List[Dict[str, Any]],
    current_measurement: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Computes patient personal baseline and deviation metrics.
    If current_measurement is not provided, the latest item in measurements is used.
    """
    if not measurements:
        return {}

    baseline_result = {}

    curr = current_measurement or measurements[-1]

    for vital in TARGET_VITALS:
        values = [
            float(m[vital])
            for m in measurements
            if m.get(vital) is not None and not np.isnan(float(m[vital]))
        ]

        if not values:
            continue

        mean_val = float(np.mean(values))
        std_val = float(np.std(values)) if len(values) > 1 else MIN_STD_FALLBACKS.get(vital, 2.0)
        if std_val < 0.01:
            std_val = MIN_STD_FALLBACKS.get(vital, 2.0)

        current_val = curr.get(vital)
        if current_val is not None and not np.isnan(float(current_val)):
            c_val = float(current_val)
            pct_deviation = round(((c_val - mean_val) / mean_val) * 100.0, 2)
            z_score = round((c_val - mean_val) / std_val, 2)
        else:
            c_val = None
            pct_deviation = 0.0
            z_score = 0.0

        baseline_result[vital] = {
            "mean": round(mean_val, 2),
            "std": round(std_val, 2),
            "sample_count": len(values),
            "current_value": c_val,
            "percent_deviation": pct_deviation,
            "z_score": z_score
        }

    return baseline_result
