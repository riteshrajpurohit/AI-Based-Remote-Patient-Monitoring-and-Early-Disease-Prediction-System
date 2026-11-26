"""
Authentication routes for PT028.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import User, Patient
from backend.schemas import UserRegister, UserLogin, UserResponse, Token
from backend.auth import (
    get_password_hash,
    verify_password,
    create_access_token,
    get_current_user
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_in: UserRegister, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == user_in.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email already exists"
        )

    user = User(
        name=user_in.name,
        email=user_in.email,
        password_hash=get_password_hash(user_in.password),
        role=user_in.role
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    patient_id = None
    if user.role == "patient":
        patient = Patient(
            user_id=user.id,
            age=user_in.age if user_in.age is not None else 40,
            gender=user_in.gender or "Male",
            height=user_in.height if user_in.height is not None else 170.0,
            weight=user_in.weight if user_in.weight is not None else 70.0,
            medical_history=user_in.medical_history or ""
        )
        db.add(patient)
        db.commit()
        db.refresh(patient)
        patient_id = patient.id

    return UserResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        role=user.role,
        patient_id=patient_id,
        created_at=user.created_at
    )


@router.post("/login", response_model=Token)
def login(user_in: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == user_in.email).first()
    if not user or not verify_password(user_in.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    patient_id = user.patient.id if user.patient else None
    token = create_access_token(data={"sub": user.email, "role": user.role, "user_id": user.id})

    return Token(
        access_token=token,
        token_type="bearer",
        user=UserResponse(
            id=user.id,
            name=user.name,
            email=user.email,
            role=user.role,
            patient_id=patient_id,
            created_at=user.created_at
        )
    )


@router.get("/me", response_model=UserResponse)
def get_profile(current_user: User = Depends(get_current_user)):
    patient_id = current_user.patient.id if current_user.patient else None
    return UserResponse(
        id=current_user.id,
        name=current_user.name,
        email=current_user.email,
        role=current_user.role,
        patient_id=patient_id,
        created_at=current_user.created_at
    )
