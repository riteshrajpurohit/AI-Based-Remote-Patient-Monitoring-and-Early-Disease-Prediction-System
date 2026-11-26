# PT028: AI-Based Remote Patient Monitoring and Early Disease Prediction System

[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-1.0.0-009688.svg)](https://fastapi.tiangolo.com/)
[![React 18](https://img.shields.io/badge/React-18-61DAFB.svg)](https://react.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind-3.4-38B2AC.svg)](https://tailwindcss.com/)
[![Tests](https://img.shields.io/badge/pytest-7%20passed-brightgreen.svg)]()

PT028 is a research-grade **Remote Patient Monitoring (RPM) and Early Disease Prediction System** designed to bridge the gap between static point-in-time machine learning models and dynamic longitudinal physiological monitoring. It integrates 4 supervised disease prediction models (Cardiovascular Disease, Type-2 Diabetes, Chronic Kidney Disease, and Liver Disease), dual-tier Explainable AI (SHAP), personalized baseline deviation analysis, trend velocity estimation, risk trajectory tracking, and an interactive patient monitoring simulator.

---

## 1. System Architecture

```mermaid
flowchart TD
    subgraph Data Layer
        D1[Raw Datasets<br/>Cardio, Diabetes, CKD, Liver] --> P[Preprocessing Pipeline<br/>preprocess.py]
        P --> DC[Clean Datasets<br/>data/processed/*.csv]
        W[Longitudinal Generator<br/>generate_wearable_data.py] --> WC[Wearable Telemetry<br/>wearable_clean.csv]
    end

    subgraph Machine Learning & Explainability
        DC --> TR[Model Training & Benchmarking<br/>LR vs RF vs XGBoost]
        TR --> M[Best Saved Models & Preprocessors<br/>model.pkl, preprocessor.pkl]
        M --> SHAP[TreeExplainer & LinearExplainer<br/>explainer.pkl]
    end

    subgraph Backend Core Research Engines
        M & SHAP --> API[FastAPI Backend Server<br/>Port 8000]
        API <--> DB[(SQLite Database<br/>healthcare.db)]
        API --> BE[Personal Baseline Engine<br/>Mean, Std, % Dev, Z-Score]
        API --> TE[Trend Engine<br/>7-Day Rolling Avg & Slope]
        API --> RE[Risk Trajectory Engine<br/>Temporal Sequence Mapping]
        API --> AE[Smart Alert Engine<br/>Multi-Signal Triage GREEN/AMBER/RED]
        API --> XAI[Dual-Tier XAI Formatter<br/>Patient Text & Clinician Charts]
        API --> SIM[Patient Simulator Engine<br/>POST /simulate/{id}/next-day]
    end

    subgraph Clinical Frontend
        API <--> FE[React + Vite + Tailwind CSS Dashboard<br/>Port 5173]
        FE --> PD[Patient Dashboard<br/>Vitals, 4 Disease Cards, Trends, XAI]
        FE --> DD[Doctor Dashboard<br/>Triage KPIs, Urgency Table, SHAP Bar Charts]
    end
```

---

## 2. Core Research Innovations

### 1. The Core Research Question
> *"Does personalized longitudinal context improve clinical risk assessment compared with isolated static measurements?"*

Static single-day vital measurements frequently fail to detect early decompensation because a reading (e.g., Systolic BP of 132 mmHg) may appear normal according to population-wide cutoffs, yet represents a critical $+18\%$ spike for an individual with a personal baseline of 112 mmHg. 

To solve this, PT028 combines:
1. **Personal Statistical Baseline Engine**: Evaluates current telemetry against the patient's individual historical distribution:
   $$\% \text{ Deviation} = \frac{V_{\text{current}} - \mu_{\text{base}}}{\mu_{\text{base}}} \times 100, \quad Z\text{-Score} = \frac{V_{\text{current}} - \mu_{\text{base}}}{\sigma_{\text{base}}}$$
2. **Velocity of Change (Trend Slope)**: Computes the 7-day rolling average and linear regression slope ($m$) to capture whether a vital parameter is accelerating upward.
3. **Risk Trajectory Sequence**: Eliminates arbitrary 0–100 health scores in favor of qualitative clinical step progressions (`STABLE → INCREASING → HIGH`).
4. **Smart Alert Engine**: Fuses ML risk, baseline deviation, positive velocity, and persistence ($\ge 3$ consecutive abnormal readings) to eliminate threshold alert fatigue.

### 2. Dual-Tier Explainable AI (XAI)
Every inference runs SHAP (SHapley Additive exPlanations) and produces two dedicated presentation layers:
- **Patient-Friendly Layer**: Plain, empathetic, non-technical natural language (e.g., *"Your predicted cardiovascular risk is mainly influenced by increasing systolic blood pressure, elevated glucose, and body weight..."*).
- **Clinician/Doctor Layer**: Quantified feature importance array with relative percentage contributions for interactive bar charts.

---

## 3. Research Paper Ablation Study

Evaluated on the 180-day longitudinal cohort ($N=9,000$ daily observations, 50 patients) using XGBoost across **5-Fold Stratified Cross-Validation**:

| Experimental Setup | Features | ROC-AUC | F1-Score | Precision | Recall | Accuracy |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Experiment 1 (Current Data Only)** | 9 | 0.9913 ± 0.0035 | 0.9451 ± 0.0070 | 0.9943 | 0.9007 | 0.9911 |
| **Experiment 2 (Current + Trend)** | 19 | 0.9944 ± 0.0033 | 0.9472 ± 0.0055 | 0.9958 | 0.9033 | 0.9914 |
| **Experiment 3 (Current + Trend + Baseline)** | 34 | **0.9953 ± 0.0027** | **0.9507 ± 0.0066** | **0.9986** | **0.9072** | **0.9920** |

*Artifacts: `ml/ablation_results.json`, `ml/ablation_results.csv`, `docs/figures/ablation_metrics_comparison.png`, and `docs/figures/ablation_roc_curves.png`.*

---

## 4. Supervised Disease Model Benchmarks

Each disease model was trained on cleaned clinical datasets using stratified 80/20 train-test splits:

| Disease | Best Selected Model | ROC-AUC | Accuracy | F1-Score | Precision | Recall |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Cardiovascular** | **XGBoost** | **0.8079** | 0.7409 | 0.7246 | 0.7638 | 0.6893 |
| **Diabetes (Pima)** | **XGBoost** | **0.8294** | 0.7597 | 0.6337 | 0.6809 | 0.5926 |
| **Kidney (CKD)** | **XGBoost** | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| **Liver (ILPD)** | **Logistic Regression** | **0.8306** | 0.7350 | 0.8377 | 0.7407 | 0.9639 |

*Full metrics and confusion matrices are preserved in `ml/<disease>/metrics.json`.*

---

## 5. Repository Directory Layout

```
├── requirements.txt                   # Backend & ML dependencies
├── preprocess.py                      # Master preprocessing orchestrator
├── train.py                           # Master model training & evaluation runner
├── predict.py                         # Unified prediction router with SHAP
├── DATASET_SOURCES.md                 # Full dataset audit & clinical documentation
├── data/
│   ├── raw/                           # Original raw CSVs (untouched)
│   └── processed/                     # Cleaned clinical & synthetic datasets
├── ml/
│   ├── common.py                      # Preprocessor, metrics, SHAP utilities
│   ├── cardiovascular/                # Cardio preprocess, train, predict, model.pkl
│   ├── diabetes/                      # Diabetes preprocess, train, predict, model.pkl
│   ├── kidney/                        # Kidney preprocess, train, predict, model.pkl
│   ├── liver/                         # Liver preprocess, train, predict, model.pkl
│   ├── monitoring/                    # Longitudinal wearable dataset generator
│   └── ablation_study.py              # 5-fold cross-validation research ablation script
├── backend/
│   ├── database.py & models.py        # SQLite + SQLAlchemy ORM models
│   ├── auth.py & schemas.py           # JWT authentication & Pydantic schemas
│   ├── engines/                       # Baseline, Trend, Trajectory, Alert & XAI engines
│   ├── routers/                       # Modular FastAPI endpoint routers
│   ├── seed.py                        # Database seeder (Doctor + 5 Patients)
│   ├── main.py                        # FastAPI application entrypoint
│   └── healthcare.db                  # Local SQLite database
├── frontend/
│   ├── package.json                   # React 18, Vite, Recharts, Lucide-React
│   ├── tailwind.config.js             # Clinical design system theme
│   ├── src/
│   │   ├── api.js                     # Centralized Axios API client
│   │   ├── context/AuthContext.jsx    # Session provider with 1-click demo logins
│   │   ├── pages/                     # Login, PatientDashboard, DoctorDashboard
│   │   └── components/                # Navbar, Footer, Modals, SeverityBadges
└── tests/
    └── test_e2e.py                    # End-to-end pytest verification suite
```

---

## 6. Quick Start Guide

### Prerequisites
- Python 3.10+ (Python 3.12 recommended)
- Node.js 18+ and npm
- Homebrew OpenMP (`brew install libomp` on macOS for XGBoost)

### Step 1: Environment Setup
```bash
# 1. Create and activate Python virtual environment
python3 -m venv venv
source venv/bin/activate

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Seed Database with Doctor and Flagship Patient Profiles
python backend/seed.py
```

### Step 2: Start the FastAPI Backend
```bash
source venv/bin/activate
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
*Backend active at: [http://localhost:8000](http://localhost:8000) (Swagger Docs: [http://localhost:8000/docs](http://localhost:8000/docs))*

### Step 3: Start the React Frontend
```bash
cd frontend
npm install
npm run dev
```
*Frontend active at: [http://localhost:5173](http://localhost:5173)*

---

## 7. Viva Presentation & Live Demo Walkthrough

### 1-Click Fast Login
On [http://localhost:5173/login](http://localhost:5173/login), use the top quick-demo buttons:
- Click **"Rahul (Patient)"** to sign in immediately as Flagship Patient Rahul Sharma (`rahul@pt028.com` / `patient123`).
- Click **"Dr. Rao (Doctor)"** to inspect the Clinician Oversight Dashboard (`doctor@pt028.com` / `doctor123`).

### Demonstrating the Patient Simulator (+1 Day)
1. Log in as **Rahul Sharma**.
2. Notice his 7-day initial deteriorating curve: Blood pressure is elevated ($148/94\text{ mmHg}$), with Cardiovascular ML Risk at $82.8\%$ (`HIGH`, `RED` alert).
3. Click the **"Simulate Next Day (+1 Day)"** button in the top header.
4. Watch the entire dashboard live-update:
   - A new telemetry observation is injected.
   - All 4 ML models re-predict in real time.
   - Personal baseline deviation tags update.
   - The **Risk Trajectory Timeline** advances visually.
   - The **"Why did my risk change?"** Explainable AI card updates with plain-English reasons.

### Demonstrating Clinician Triage & SHAP Charts
1. Switch to **Dr. Rao** via the navbar demo switcher.
2. View the **Triage KPI Strip** and the **Priority Patient Table**, where patients are sorted by urgency score.
3. Click on **Rahul Sharma** to open the **Patient Deep-Dive Inspection Panel**:
   - Inspect the Recharts vitals history.
   - Scroll down to the **Technical SHAP Attribution Panel** to view the horizontal bar chart quantifying exact positive and negative SHAP contributions for Cardiovascular, Diabetes, Kidney, or Liver models.
   - Acknowledge active clinical alerts with one click.

---

## 8. Automated Test Suite

Run the full end-to-end verification test suite:
```bash
./venv/bin/pytest tests/test_e2e.py -v
```
Output:
```
tests/test_e2e.py::test_ml_models_and_shap_explainability PASSED         [ 14%]
tests/test_e2e.py::test_authentication_and_jwt_roles PASSED              [ 28%]
tests/test_e2e.py::test_measurement_ingestion PASSED                     [ 42%]
tests/test_e2e.py::test_prediction_and_dual_tier_xai PASSED              [ 57%]
tests/test_e2e.py::test_trend_and_baseline_calculation PASSED            [ 71%]
tests/test_e2e.py::test_smart_alert_escalation PASSED                    [ 85%]
tests/test_e2e.py::test_patient_simulator_5_day_trajectory_shift PASSED  [100%]

======================== 7 passed in 3.04s ========================
```

---

## 9. Regulatory & Clinical Disclaimer

> [!CAUTION]
> **Clinical Safety Notice**:
> PT028 is developed as an **AI-Assisted Risk Assessment and Early-Warning Decision Support Tool**. It is designed to assist healthcare professionals and remote monitoring staff. It is not approved as an autonomous clinical diagnosis device and does not replace professional medical evaluation, laboratory confirmation, or physician judgment.
