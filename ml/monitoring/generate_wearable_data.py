"""
Synthetic Wearable Longitudinal Data Generator for PT028.
Generates realistic 180-day longitudinal biometric telemetry for 50 simulated patients
covering 3 distinct clinical archetypes:
1. Stable patients (ID 1-25)
2. Gradually Deteriorating patients (ID 26-40) - progressive multi-day drift
3. Acute Spike patients (ID 41-50) - episodic 1-3 day acute exacerbations

Target file: data/processed/wearable_clean.csv
Daily columns:
patient_id, day, heart_rate, systolic_bp, diastolic_bp, glucose, spo2, weight, steps, sleep_hours, stress_level
"""

import os
import numpy as np
import pandas as pd


def generate_wearable_dataset(
    num_patients: int = 50,
    days: int = 180,
    output_path: str = "data/processed/wearable_clean.csv",
    seed: int = 42
) -> pd.DataFrame:
    np.random.seed(seed)
    records = []

    for pid in range(1, num_patients + 1):
        # Determine archetype
        if pid <= 25:
            archetype = "stable"
        elif pid <= 40:
            archetype = "gradually_deteriorating"
        else:
            archetype = "acute_spike"

        # Baseline parameters per patient
        base_hr = np.random.uniform(65, 75)
        base_sbp = np.random.uniform(114, 124)
        base_dbp = np.random.uniform(74, 82)
        base_glucose = np.random.uniform(88, 104)
        base_spo2 = np.random.uniform(97.5, 99.0)
        base_weight = np.random.uniform(65.0, 88.0)
        base_steps = np.random.uniform(6500, 9000)
        base_sleep = np.random.uniform(7.0, 8.2)
        base_stress = np.random.uniform(2.0, 3.5)

        # Deterioration schedule for archetype 2
        # Starts gradual deterioration around day 135 to 150 over 14 days
        deterioration_start = np.random.randint(130, 145) if archetype == "gradually_deteriorating" else 999
        deterioration_duration = np.random.randint(10, 15)

        # Acute spike days for archetype 3
        # 2-3 acute events across the 180 days, each lasting 2-3 days
        spike_windows = []
        if archetype == "acute_spike":
            spike_start_1 = np.random.randint(40, 55)
            spike_start_2 = np.random.randint(105, 120)
            spike_start_3 = np.random.randint(155, 170)
            for s_start in [spike_start_1, spike_start_2, spike_start_3]:
                dur = np.random.randint(2, 4)
                spike_windows.append(set(range(s_start, s_start + dur)))

        cur_weight = base_weight

        for d in range(1, days + 1):
            # Day-of-week effect (slight activity variations)
            dow = (d % 7)
            weekend_boost = 600 if dow in [5, 6] else 0

            # Compute clinical drift factors
            hr_drift = 0.0
            sbp_drift = 0.0
            dbp_drift = 0.0
            gluc_drift = 0.0
            spo2_drift = 0.0
            steps_factor = 1.0
            sleep_drift = 0.0
            stress_drift = 0.0

            if archetype == "gradually_deteriorating":
                if d >= deterioration_start:
                    progress = min(1.0, (d - deterioration_start) / float(deterioration_duration))
                    # Escalating deterioration
                    hr_drift = progress * np.random.uniform(20.0, 30.0)
                    sbp_drift = progress * np.random.uniform(32.0, 48.0)
                    dbp_drift = progress * np.random.uniform(18.0, 26.0)
                    gluc_drift = progress * np.random.uniform(55.0, 95.0)
                    spo2_drift = -progress * np.random.uniform(3.5, 6.0)
                    steps_factor = max(0.35, 1.0 - (progress * 0.55))
                    sleep_drift = -progress * np.random.uniform(1.8, 2.5)
                    stress_drift = progress * np.random.uniform(4.0, 6.0)
                    # Fluid retention/edema weight gain
                    cur_weight += 0.02 * progress

            elif archetype == "acute_spike":
                is_spike = any(d in win for win in spike_windows)
                if is_spike:
                    hr_drift = np.random.uniform(35.0, 52.0)
                    sbp_drift = np.random.uniform(42.0, 68.0)
                    dbp_drift = np.random.uniform(22.0, 34.0)
                    gluc_drift = np.random.uniform(70.0, 120.0)
                    spo2_drift = -np.random.uniform(4.5, 7.5)
                    steps_factor = np.random.uniform(0.18, 0.35)
                    sleep_drift = -np.random.uniform(2.5, 3.8)
                    stress_drift = np.random.uniform(5.5, 7.0)

            # Daily stochastic noise
            hr = int(np.clip(base_hr + hr_drift + np.random.normal(0, 2.5), 45, 160))
            sbp = int(np.clip(base_sbp + sbp_drift + np.random.normal(0, 3.5), 85, 230))
            dbp = int(np.clip(base_dbp + dbp_drift + np.random.normal(0, 2.2), 50, 140))
            # Ensure sbp > dbp by clinical margin
            if sbp <= dbp + 15:
                sbp = dbp + 20

            glucose = round(float(np.clip(base_glucose + gluc_drift + np.random.normal(0, 4.0), 65, 350)), 1)
            spo2 = round(float(np.clip(base_spo2 + spo2_drift + np.random.normal(0, 0.35), 85.0, 100.0)), 1)
            cur_weight = round(float(cur_weight + np.random.normal(0, 0.08)), 1)
            steps = int(np.clip((base_steps + weekend_boost) * steps_factor + np.random.normal(0, 500), 250, 25000))
            sleep_hours = round(float(np.clip(base_sleep + sleep_drift + np.random.normal(0, 0.35), 2.5, 11.0)), 1)
            stress_level = int(np.clip(round(base_stress + stress_drift + np.random.normal(0, 0.6)), 1, 10))

            records.append({
                "patient_id": pid,
                "day": d,
                "heart_rate": hr,
                "systolic_bp": sbp,
                "diastolic_bp": dbp,
                "glucose": glucose,
                "spo2": spo2,
                "weight": cur_weight,
                "steps": steps,
                "sleep_hours": sleep_hours,
                "stress_level": stress_level
            })

    df = pd.DataFrame(records)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"[Wearable] Generated {len(df)} records across {num_patients} patients and {days} days.")
    print(f"[Wearable] Dataset saved successfully to {output_path}")
    return df


if __name__ == "__main__":
    generate_wearable_dataset()
