"""
Trend Analysis Engine for PT028.
Computes 7-day rolling averages, linear regression slopes (velocity of change),
and directional classifications (INCREASING, STABLE, DECREASING) for longitudinal vitals.
"""

from typing import List, Dict, Any
import numpy as np


TARGET_VITALS = ["heart_rate", "systolic_bp", "diastolic_bp", "glucose", "spo2", "weight"]


def compute_linear_slope(y_values: List[float]) -> float:
    """Computes linear regression slope over sequential observations."""
    n = len(y_values)
    if n < 2:
        return 0.0
    x = np.arange(n)
    y = np.array(y_values)
    x_mean = np.mean(x)
    y_mean = np.mean(y)
    numerator = np.sum((x - x_mean) * (y - y_mean))
    denominator = np.sum((x - x_mean) ** 2)
    if denominator == 0:
        return 0.0
    return float(numerator / denominator)


def classify_trend(vital: str, slope: float) -> str:
    """Classifies velocity of change into clinical trend directions."""
    if vital == "spo2":
        # For SpO2, negative slope signifies clinical deterioration
        if slope < -0.15:
            return "DECREASING"
        elif slope > 0.15:
            return "INCREASING"
        else:
            return "STABLE"
    else:
        # For HR, BP, Glucose, Weight
        if slope > 0.4:
            return "INCREASING"
        elif slope < -0.4:
            return "DECREASING"
        else:
            return "STABLE"


def compute_vitals_trends(
    measurements: List[Dict[str, Any]],
    window_size: int = 7
) -> Dict[str, Any]:
    """
    Computes 7-day rolling average, slope, and trend direction for each vital.
    """
    if not measurements:
        return {}

    trends_result = {}

    for vital in TARGET_VITALS:
        values = [
            float(m[vital])
            for m in measurements
            if m.get(vital) is not None and not np.isnan(float(m[vital]))
        ]

        if not values:
            continue

        # 7-day rolling average (or last window_size values)
        recent_values = values[-window_size:] if len(values) >= window_size else values
        rolling_avg = float(np.mean(recent_values))

        # Linear slope over recent readings (velocity of change)
        slope = compute_linear_slope(recent_values)

        direction = classify_trend(vital, slope)

        trends_result[vital] = {
            "rolling_avg_7d": round(rolling_avg, 2),
            "slope": round(slope, 4),
            "trend_direction": direction,
            "recent_readings_count": len(recent_values),
            "latest_value": round(values[-1], 2)
        }

    return trends_result
