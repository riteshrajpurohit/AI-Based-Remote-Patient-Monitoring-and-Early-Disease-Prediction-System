# PT028: Dataset Sources, Clinical Metadata, and Preprocessing Specifications

This document provides a comprehensive audit of all raw clinical training datasets and synthetic telemetry streams utilized within **PT028: AI-Based Remote Patient Monitoring and Early Disease Prediction System**.

---

## 1. Clinical Training Datasets (Benchmarking & Supervised Learning)

### 1.1 Cardiovascular Disease Dataset
- **Source**: Kaggle Cardiovascular Disease Dataset (`cardio_train.csv`)
- **Originating Institution**: Clinical examination data from 70,000 patient records.
- **Raw File**: `data/raw/cardiovascular.csv` (Semicolon `;` delimited, 70,000 rows × 13 columns).
- **Target Variable**: `cardio` (Binary: `0` = No Cardiovascular Disease, `1` = Diagnosed Disease).
- **Features**:
  - `age`: Objective feature, initially recorded in days.
  - `gender`: Categorical (`1` = Female, `2` = Male).
  - `height`: Continuous (cm).
  - `weight`: Continuous (kg).
  - `ap_hi`: Systolic blood pressure (mmHg).
  - `ap_lo`: Diastolic blood pressure (mmHg).
  - `cholesterol`: Ordinal (`1` = Normal, `2` = Above Normal, `3` = Well Above Normal).
  - `gluc`: Glucose level (`1` = Normal, `2` = Above Normal, `3` = Well Above Normal).
  - `smoke`: Binary (`0` = Non-smoker, `1` = Smoker).
  - `alco`: Binary (`0` = Does not consume alcohol, `1` = Consumes alcohol).
  - `active`: Binary (`0` = Sedentary, `1` = Physically active).
- **Preprocessing Pipeline Applied (`ml/cardiovascular/preprocess.py`)**:
  - Automatic delimiter detection (supports `;` and `,`).
  - Drop identifier column (`id`).
  - Age conversion: Transformed from days to integer years: $\text{Age}_{\text{years}} = \text{round}(\text{Age}_{\text{days}} / 365.25)$.
  - Body Mass Index (BMI) derivation: $\text{BMI} = \frac{\text{Weight (kg)}}{(\text{Height (cm)} / 100)^2}$.
  - Physiological BP outlier filtering: Retained clinically plausible blood pressure observations ($60 \le \text{ap\_hi} \le 250$, $40 \le \text{ap\_lo} \le 150$, $\text{ap\_hi} > \text{ap\_lo}$).
  - Cleaned output: `data/processed/cardiovascular_clean.csv` (68,667 rows × 13 columns).

---

### 1.2 Type-2 Diabetes Dataset
- **Source**: National Institute of Diabetes and Digestive and Kidney Diseases (NIDDK), Pima Indians Diabetes Dataset.
- **Raw File**: `data/raw/diabetes.csv` (768 rows × 9 columns).
- **Target Variable**: `Outcome` (Binary: `0` = Non-diabetic, `1` = Diabetic).
- **Features**:
  - `Pregnancies`: Number of times pregnant.
  - `Glucose`: Plasma glucose concentration at 2 hours in an oral glucose tolerance test.
  - `BloodPressure`: Diastolic blood pressure (mmHg).
  - `SkinThickness`: Triceps skin fold thickness (mm).
  - `Insulin`: 2-Hour serum insulin (mu U/ml).
  - `BMI`: Body mass index (weight in kg/(height in m)^2).
  - `DiabetesPedigreeFunction`: Diabetes pedigree genetic predisposition score.
  - `Age`: Age in years.
- **Preprocessing Pipeline Applied (`ml/diabetes/preprocess.py`)**:
  - Biologically impossible zeros in `Glucose` ($N=5$), `BloodPressure` ($N=35$), `SkinThickness` ($N=227$), `Insulin` ($N=374$), and `BMI` ($N=11$) replaced with the median of non-zero observations.
  - Cleaned output: `data/processed/diabetes_clean.csv` (768 rows × 9 columns).

---

### 1.3 Chronic Kidney Disease (CKD) Dataset
- **Source**: UCI Machine Learning Repository & Kaggle CKD Dataset (Apollo Hospitals clinical telemetry).
- **Raw File**: `data/raw/kidney.csv` (400 rows × 26 columns).
- **Target Variable**: `classification` (Mapped to binary: `1` = Chronic Kidney Disease, `0` = Not CKD).
- **Features (24 Predictors)**:
  - Numeric: `age`, `bp` (blood pressure), `sg` (specific gravity), `al` (albumin), `su` (sugar), `bgr` (blood glucose random), `bu` (blood urea), `sc` (serum creatinine), `sod` (sodium), `pot` (potassium), `hemo` (hemoglobin), `pcv` (packed cell volume), `wc` (white blood cell count), `rc` (red blood cell count).
  - Categorical: `rbc` (red blood cells), `pc` (pus cells), `pcc` (pus cell clumps), `ba` (bacteria), `htn` (hypertension), `dm` (diabetes mellitus), `cad` (coronary artery disease), `appet` (appetite), `pe` (pedal edema), `ane` (anemia).
- **Preprocessing Pipeline Applied (`ml/kidney/preprocess.py`)**:
  - Dropped index identifier (`id`).
  - String cleaning: Stripped whitespace, trailing tabs, and corrupted tokens (e.g., `\t?`, `\tno`, `\tyes`, `ckd\t`).
  - Cast stringified numeric columns (`pcv`, `wc`, `rc`) to float.
  - Median imputation for numeric features.
  - Mode imputation and standard binary mapping for categorical indicators (`normal: 1`, `abnormal: 0`, `present: 1`, `notpresent: 0`, `yes: 1`, `no: 0`, `good: 1`, `poor: 0`).
  - Cleaned output: `data/processed/kidney_clean.csv` (400 rows × 25 columns).

---

### 1.4 Indian Liver Patient Records (ILPD) Dataset
- **Source**: UCI Machine Learning Repository & Kaggle Indian Liver Patient Records.
- **Raw File**: `data/raw/liver.csv` (583 rows × 11 columns).
- **Target Variable**: `Dataset` (Mapped: `1` = Diagnosed Liver Disease, `0` = Healthy Non-Disease).
- **Features**:
  - `Age`: Age of the patient.
  - `Gender`: Gender of the patient (`Male`, `Female`).
  - `Total_Bilirubin`, `Direct_Bilirubin`: Serum bilirubin levels (mg/dL).
  - `Alkaline_Phosphotase`: Serum enzyme (IU/L).
  - `Alamine_Aminotransferase` (ALT): Serum aminotransferase (IU/L).
  - `Aspartate_Aminotransferase` (AST): Serum aminotransferase (IU/L).
  - `Total_Protiens`: Total protein concentration (g/dL).
  - `Albumin`: Serum albumin concentration (g/dL).
  - `Albumin_and_Globulin_Ratio`: Ratio of albumin to globulin proteins.
- **Preprocessing Pipeline Applied (`ml/liver/preprocess.py`)**:
  - Imputed missing values in `Albumin_and_Globulin_Ratio` ($N=4$) with the feature median ($0.93$).
  - Binary encoded `Gender` (`Male: 1, Female: 0`).
  - Remapped target `Dataset`: transformed from raw Kaggle convention (`1: Disease, 2: No Disease`) to clean machine learning binary standard (`1: Disease, 0: No Disease`).
  - Cleaned output: `data/processed/liver_clean.csv` (583 rows × 11 columns).

---

## 2. Longitudinal Synthetic Wearable Telemetry Dataset

- **Generator Script**: `ml/monitoring/generate_wearable_data.py`
- **Output File**: `data/processed/wearable_clean.csv`
- **Cohort Scale**: 50 simulated patients across 180 consecutive monitoring days (**9,000 daily observations**).
- **Daily Telemetry Attributes**:
  - `patient_id` (1–50)
  - `day` (1–180)
  - `heart_rate` (bpm)
  - `systolic_bp` (mmHg)
  - `diastolic_bp` (mmHg)
  - `glucose` (mg/dL)
  - `spo2` (%)
  - `weight` (kg)
  - `steps` (count/day)
  - `sleep_hours` (hours/day)
  - `stress_level` (1–10 clinical scale)

### Clinical Archetype Stratification
1. **Stable Patients (IDs 1–25)**:
   - Physiological vitals remain within healthy homeostasis across all 180 days with standard diurnal and stochastic variations ($\text{HR} \approx 65\text{--}75\text{ bpm}$, $\text{BP} \approx 115\text{--}125 / 74\text{--}82\text{ mmHg}$, $\text{SpO}_2 \ge 97.5\%$).
2. **Gradually Deteriorating Patients (IDs 26–40)**:
   - Commences with stable baselines, followed by a multi-day progressive decompensation window (days 130–145 onwards). Vitals exhibit progressive upward drift: HR $+20\text{--}30\text{ bpm}$, Systolic BP $+32\text{--}48\text{ mmHg}$, Diastolic BP $+18\text{--}26\text{ mmHg}$, Glucose $+55\text{--}95\text{ mg/dL}$, fluid retention weight gain, and drops in SpO2 ($91\text{--}94\%$) and daily physical activity.
3. **Acute Crisis Spike Patients (IDs 41–50)**:
   - Stable baseline punctuated by 2–3 acute episodic exacerbations lasting 1–3 days (e.g., days 45–47, 110–112, 162–164) where Systolic BP spikes to $165\text{--}195\text{ mmHg}$, HR spikes to $110\text{--}135\text{ bpm}$, Glucose elevates to $175\text{--}240\text{ mg/dL}$, and SpO2 dips to $89\text{--}93\%$.

---

> [!IMPORTANT]
> **Ethical & Regulatory Evaluation Notice**:
> The longitudinal wearable dataset (`wearable_clean.csv`) is generated purely for research simulation, longitudinal algorithm benchmarking, ablation studies, and software demonstration purposes. It is not derived from identifiable patient health records (PHI).
