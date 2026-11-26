"""
Risk Trajectory Engine for PT028.
Analyzes historical risk predictions to output chronological Risk Trajectory string
(e.g., STABLE → STABLE → INCREASING → HIGH) and an overall_monitoring_status
('STABLE', 'INCREASING RISK', 'HIGH RISK').

CRITICAL CONSTRAINT: No arbitrary 0-100 'Overall Health Score' is computed.
"""

from typing import List, Dict, Any


LEVEL_TO_TRAJECTORY_MAP = {
    "LOW": "STABLE",
    "MEDIUM": "INCREASING",
    "HIGH": "HIGH"
}


def compute_risk_trajectory(
    predictions: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Computes chronological trajectory sequence and overall monitoring status.
    Predictions are expected to be in ascending chronological order.
    """
    if not predictions:
        return {
            "trajectory": "STABLE",
            "overall_monitoring_status": "STABLE",
            "latest_risk_levels": {},
            "trajectory_steps": ["STABLE"]
        }

    # Group predictions by timestamp or sequential steps
    # We also keep track of the latest prediction per disease
    latest_per_disease = {}
    time_grouped = {}

    for pred in predictions:
        d = pred["disease"]
        ts = str(pred.get("timestamp", ""))[:19]
        latest_per_disease[d] = pred

        if ts not in time_grouped:
            time_grouped[ts] = []
        time_grouped[ts].append(pred)

    # For each chronological step, determine peak composite risk level
    steps = []
    for ts in sorted(time_grouped.keys()):
        batch = time_grouped[ts]
        levels = [p.get("risk_level", "LOW").upper() for p in batch]
        if "HIGH" in levels:
            step_state = "HIGH"
        elif "MEDIUM" in levels:
            step_state = "INCREASING"
        else:
            step_state = "STABLE"

        # Only append if state differs from previous, or at start/end
        if not steps or steps[-1] != step_state or len(steps) < 4:
            steps.append(step_state)

    if not steps:
        steps = ["STABLE"]

    trajectory_str = " → ".join(steps)

    # Determine overall_monitoring_status based on current latest status
    latest_levels = [p.get("risk_level", "LOW").upper() for p in latest_per_disease.values()]
    if "HIGH" in latest_levels or steps[-1] == "HIGH":
        overall_status = "HIGH RISK"
    elif "MEDIUM" in latest_levels or steps[-1] == "INCREASING":
        overall_status = "INCREASING RISK"
    else:
        overall_status = "STABLE"

    return {
        "trajectory": trajectory_str,
        "overall_monitoring_status": overall_status,
        "trajectory_steps": steps,
        "latest_per_disease": {
            d: {
                "risk_probability": p["risk_probability"],
                "risk_level": p["risk_level"]
            }
            for d, p in latest_per_disease.items()
        }
    }
