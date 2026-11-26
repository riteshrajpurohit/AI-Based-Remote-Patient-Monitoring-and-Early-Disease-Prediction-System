"""
FastAPI Backend Application Entrypoint for PT028:
AI-Based Remote Patient Monitoring and Early Disease Prediction System.
"""

import os
import sys
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Ensure project root is in sys.path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from backend.database import engine, Base
import backend.models
from backend.routers import (
    auth_router,
    patient_router,
    measurement_router,
    prediction_router,
    alert_router,
    simulation_router
)

# Initialize database schema
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="PT028: AI-Based Remote Patient Monitoring and Early Disease Prediction API",
    description=(
        "Production-grade backend integrating Multi-Disease Machine Learning models (Cardiovascular, "
        "Diabetes, Chronic Kidney Disease, Liver Disease), SHAP Explainability, Personal Baseline Analysis, "
        "Velocity-of-change Trend Engines, Longitudinal Trajectory Mapping, and Smart Heuristic Alerts."
    ),
    version="1.0.0"
)

# Configure CORS
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "*"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Routers
app.include_router(auth_router.router)
app.include_router(patient_router.router)
app.include_router(measurement_router.router)
app.include_router(prediction_router.router)
app.include_router(alert_router.router)
app.include_router(simulation_router.router)


@app.get("/", tags=["Health Check"])
def health_check():
    return {
        "status": "healthy",
        "service": "PT028 Healthcare AI Backend",
        "version": "1.0.0",
        "documentation": "/docs",
        "supported_diseases": ["cardiovascular", "diabetes", "kidney", "liver"]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
