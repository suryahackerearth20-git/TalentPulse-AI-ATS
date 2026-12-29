import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import log_audit, require_roles
from app.core.security import hash_password
from app.database.session import get_db
from app.models import (
    Application,
    AuditLog,
    Candidate,
    InterviewSchedule,
    Job,
    Organization,
    Recruiter,
    Role,
    User,
)

router = APIRouter(prefix="/admin", tags=["Super Admin"])


class OrganizationCreate(BaseModel):
    name: str
    industry: Optional[str] = "Technology"
    website: Optional[str] = None


class OrganizationUpdate(BaseModel):
    name: Optional[str] = None
    industry: Optional[str] = None
    website: Optional[str] = None
    is_active: Optional[bool] = None
    settings: Optional[dict] = None


class AdminCreateUser(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: str
    organization_id: Optional[int] = None


class UserStatusUpdate(BaseModel):
    is_active: bool


@router.get("/overview")
def global_overview(
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    return {
        "total_organizations": db.query(func.count(Organization.id)).scalar() or 0,
        "total_users": db.query(func.count(User.id)).scalar() or 0,
        "total_recruiters": db.query(func.count(Recruiter.id)).scalar() or 0,
        "total_candidates": db.query(func.count(Candidate.id)).scalar() or 0,
        "total_jobs": db.query(func.count(Job.id)).scalar() or 0,
        "total_applications": db.query(func.count(Application.id)).scalar() or 0,
        "total_interviews": db.query(func.count(InterviewSchedule.id)).scalar() or 0,
        "total_audit_events": db.query(func.count(AuditLog.id)).scalar() or 0,
    }


@router.get("/organizations")
def list_organizations(
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    orgs = db.query(Organization).order_by(Organization.id.asc()).all()
    out = []
    for o in orgs:
        out.append({
            "id": o.id,
            "name": o.name,
            "slug": o.slug,
            "industry": o.industry,
            "website": o.website,
            "is_active": o.is_active,
            "settings": json.loads(o.settings_json or "{}"),
            "user_count": db.query(func.count(User.id)).filter(User.organization_id == o.id).scalar() or 0,
            "job_count": db.query(func.count(Job.id)).filter(Job.organization_id == o.id).scalar() or 0,
            "created_at": o.created_at.isoformat() if o.created_at else None,
        })
    return out


@router.post("/organizations", status_code=status.HTTP_201_CREATED)
def create_organization(
    payload: OrganizationCreate,
    request: Request,
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    slug = payload.name.lower().strip().replace(" ", "-")[:100]
    if db.query(Organization).filter((Organization.slug == slug) | (Organization.name == payload.name)).first():
        raise HTTPException(status_code=400, detail="Organization with this name already exists.")
    org = Organization(name=payload.name.strip(), slug=slug, industry=payload.industry, website=payload.website)
    db.add(org)
    db.flush()
    log_audit(db, action="organization_created", resource_type="organization", resource_id=org.id, user=current_user, request=request)
    db.commit()
    db.refresh(org)
    return {"id": org.id, "name": org.name, "slug": org.slug, "industry": org.industry, "is_active": org.is_active}


@router.patch("/organizations/{org_id}")
def update_organization(
    org_id: int,
    payload: OrganizationUpdate,
    request: Request,
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    org = db.get(Organization, org_id)
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found.")
    if payload.name is not None:
        org.name = payload.name
    if payload.industry is not None:
        org.industry = payload.industry
    if payload.website is not None:
        org.website = payload.website
    if payload.is_active is not None:
        org.is_active = payload.is_active
    if payload.settings is not None:
        org.settings_json = json.dumps(payload.settings)
    log_audit(db, action="organization_updated", resource_type="organization", resource_id=org.id, user=current_user, request=request)
    db.commit()
    return {"id": org.id, "name": org.name, "is_active": org.is_active}


@router.get("/users")
def list_users(
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role.name if u.role else "",
            "organization_id": u.organization_id,
            "organization_name": u.organization.name if u.organization else None,
            "is_active": u.is_active,
            "created_at": u.created_at.isoformat() if u.created_at else None,
        }
        for u in users
    ]


@router.post("/users", status_code=status.HTTP_201_CREATED)
def create_user(
    payload: AdminCreateUser,
    request: Request,
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    if db.query(User).filter(User.email == payload.email.lower()).first():
        raise HTTPException(status_code=400, detail="Email already registered.")
    role = db.query(Role).filter(Role.name == payload.role).first()
    if not role:
        raise HTTPException(status_code=400, detail="Invalid role.")
    user = User(
        email=payload.email.lower(),
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        role_id=role.id,
        organization_id=payload.organization_id,
    )
    db.add(user)
    db.flush()
    if payload.role == "recruiter" and payload.organization_id:
        db.add(Recruiter(user_id=user.id, organization_id=payload.organization_id))
    log_audit(db, action="admin_user_created", resource_type="user", resource_id=user.id, user=current_user, request=request)
    db.commit()
    return {"id": user.id, "email": user.email, "role": payload.role}


@router.patch("/users/{user_id}/status")
def toggle_user_status(
    user_id: int,
    payload: UserStatusUpdate,
    request: Request,
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    user.is_active = payload.is_active
    log_audit(
        db,
        action="user_status_changed",
        resource_type="user",
        resource_id=user.id,
        user=current_user,
        details={"is_active": payload.is_active},
        request=request,
    )
    db.commit()
    return {"id": user.id, "is_active": user.is_active}


@router.get("/audit-logs")
def list_audit_logs(
    limit: int = 100,
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(min(limit, 300)).all()
    return [
        {
            "id": l.id,
            "actor_email": l.actor_email,
            "action": l.action,
            "resource_type": l.resource_type,
            "resource_id": l.resource_id,
            "details": l.details_json,
            "ip_address": l.ip_address,
            "created_at": l.created_at.isoformat() if l.created_at else None,
        }
        for l in logs
    ]
