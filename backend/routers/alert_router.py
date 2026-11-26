"""
Alert management routes for PT028.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Alert, User, Patient
from backend.schemas import AlertResponse
from backend.auth import get_current_user

router = APIRouter(prefix="/alerts", tags=["Clinical Alerts"])


@router.get("", response_model=List[AlertResponse])
def get_alerts(
    patient_id: Optional[int] = None,
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieves clinical alerts.
    Doctors can view all alerts or filter by patient_id.
    Patients view only their own alerts.
    """
    query = db.query(Alert)

    if current_user.role != "doctor":
        if not current_user.patient:
            return []
        query = query.filter(Alert.patient_id == current_user.patient.id)
    else:
        if patient_id is not None:
            query = query.filter(Alert.patient_id == patient_id)

    if status_filter:
        query = query.filter(Alert.status == status_filter.upper())

    alerts = query.order_by(Alert.timestamp.desc()).all()
    return alerts


@router.post("/{id}/acknowledge", response_model=AlertResponse)
def acknowledge_alert(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Marks an active alert as ACKNOWLEDGED.
    """
    alert = db.query(Alert).filter(Alert.id == id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    alert.status = "ACKNOWLEDGED"
    db.commit()
    db.refresh(alert)
    return alert
