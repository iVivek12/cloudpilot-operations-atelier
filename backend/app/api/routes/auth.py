from datetime import datetime, timedelta, timezone
import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import current_user
from app.core.config import settings
from app.db import get_db
from app.models.user import User
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse, UserRead, ProfileUpdate
router = APIRouter(prefix="/auth", tags=["authentication"])
password_hash = PasswordHash.recommended()
def issue_token(user: User) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    return jwt.encode({"sub": str(user.id), "exp": expires}, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.lower()
    if db.scalar(select(User).where(User.email == email)): raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = User(email=email, full_name=payload.full_name.strip(), hashed_password=password_hash.hash(payload.password))
    db.add(user); db.commit(); db.refresh(user)
    return {"access_token": issue_token(user), "user": user}
@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if not user or not password_hash.verify(payload.password, user.hashed_password): raise HTTPException(status_code=401, detail="Email or password is incorrect")
    if not user.is_active: raise HTTPException(status_code=403, detail="This account is disabled")
    return {"access_token": issue_token(user), "user": user}
@router.get("/me", response_model=UserRead)
def me(user: User = Depends(current_user)): return user

@router.patch("/me", response_model=UserRead)
def update_me(payload: ProfileUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    user.full_name = payload.full_name.strip()
    db.add(user); db.commit(); db.refresh(user)
    return user
