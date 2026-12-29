from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, log_audit
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.database.session import get_db
from app.models import Candidate, CandidateProfile, Organization, Recruiter, Role, User

router = APIRouter(prefix="/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    full_name: str = Field(min_length=2, max_length=200)
    phone: Optional[str] = None
    role: str = Field(default="candidate")  # candidate | recruiter
    organization_name: Optional[str] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class UpdateMeRequest(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=6, max_length=128)


def _serialize_user(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "phone": user.phone,
        "role": user.role.name if user.role else "candidate",
        "organization_id": user.organization_id,
        "organization_name": user.organization.name if user.organization else None,
        "is_active": user.is_active,
        "candidate_id": user.candidate.id if user.candidate else None,
        "recruiter_id": user.recruiter.id if user.recruiter else None,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == payload.email.lower()).first():
        raise HTTPException(status_code=400, detail="An account with this email already exists.")

    requested_role = payload.role.lower().strip()
    if requested_role not in {"candidate", "recruiter"}:
        raise HTTPException(status_code=400, detail="Self-registration supports 'candidate' or 'recruiter' roles.")

    role_obj = db.query(Role).filter(Role.name == requested_role).first()
    if not role_obj:
        role_obj = Role(name=requested_role, description=f"{requested_role.title()} role")
        db.add(role_obj)
        db.flush()

    org = None
    if requested_role == "recruiter":
        org_name = (payload.organization_name or "Default Organization").strip()
        slug = org_name.lower().replace(" ", "-")[:100]
        org = db.query(Organization).filter(Organization.slug == slug).first()
        if not org:
            org = Organization(name=org_name, slug=slug, industry="Technology")
            db.add(org)
            db.flush()
    else:
        org = db.query(Organization).order_by(Organization.id.asc()).first()

    user = User(
        email=payload.email.lower(),
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        phone=payload.phone,
        role_id=role_obj.id,
        organization_id=org.id if org else None,
        is_active=True,
    )
    db.add(user)
    db.flush()

    if requested_role == "recruiter" and org:
        db.add(Recruiter(user_id=user.id, organization_id=org.id))
    else:
        cand = Candidate(
            user_id=user.id,
            organization_id=org.id if org else None,
            full_name=user.full_name,
            email=user.email,
            phone=user.phone,
        )
        db.add(cand)
        db.flush()
        db.add(CandidateProfile(candidate_id=cand.id))

    log_audit(
        db,
        action="user_registered",
        resource_type="user",
        resource_id=user.id,
        user=user,
        details={"role": requested_role},
        request=request,
    )
    db.commit()
    db.refresh(user)

    access = create_access_token(str(user.id), requested_role, user.organization_id)
    refresh = create_refresh_token(str(user.id))
    return {
        "access_token": access,
        "refresh_token": refresh,
        "token_type": "bearer",
        "user": _serialize_user(user),
    }


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated. Contact your administrator.")

    role_name = user.role.name if user.role else "candidate"
    access = create_access_token(str(user.id), role_name, user.organization_id)
    refresh = create_refresh_token(str(user.id))
    log_audit(
        db,
        action="user_login",
        resource_type="user",
        resource_id=user.id,
        user=user,
        request=request,
    )
    db.commit()
    return {
        "access_token": access,
        "refresh_token": refresh,
        "token_type": "bearer",
        "user": _serialize_user(user),
    }


@router.post("/refresh")
def refresh_token(payload: RefreshRequest, db: Session = Depends(get_db)):
    decoded = decode_token(payload.refresh_token)
    if not decoded or decoded.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token.")
    user = db.get(User, int(decoded["sub"]))
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive.")
    role_name = user.role.name if user.role else "candidate"
    return {
        "access_token": create_access_token(str(user.id), role_name, user.organization_id),
        "token_type": "bearer",
    }


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return _serialize_user(current_user)


@router.patch("/me")
def update_me(
    payload: UpdateMeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
        if current_user.candidate:
            current_user.candidate.full_name = current_user.full_name
    if payload.phone is not None:
        current_user.phone = payload.phone
        if current_user.candidate:
            current_user.candidate.phone = payload.phone
    db.commit()
    db.refresh(current_user)
    return _serialize_user(current_user)


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    current_user.hashed_password = hash_password(payload.new_password)
    db.commit()
    return {"message": "Password updated successfully."}
