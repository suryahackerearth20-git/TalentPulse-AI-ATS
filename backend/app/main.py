from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.api.v1 import (
    admin,
    analytics,
    applications,
    assistant,
    auth,
    candidates,
    interviews,
    jobs,
    matching,
    notifications,
    resumes,
    ws,
)
from app.core.config import settings

limiter = Limiter(key_func=get_remote_address, default_limits=["200/minute"])

app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "Enterprise AI-Powered Recruitment & Applicant Tracking System (ATS) "
        "featuring PyMuPDF/DOCX Resume Parsing, Explainable NLP Candidate Matching, "
        "Kanban Hiring Pipeline, Interview Scheduling, AI Recruitment Assistant, and Analytics."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    return response


@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
        "version": "1.0.0",
    }


prefix = settings.API_V1_PREFIX
app.include_router(auth.router, prefix=prefix)
app.include_router(admin.router, prefix=prefix)
app.include_router(jobs.router, prefix=prefix)
app.include_router(candidates.router, prefix=prefix)
app.include_router(resumes.router, prefix=prefix)
app.include_router(applications.router, prefix=prefix)
app.include_router(matching.router, prefix=prefix)
app.include_router(interviews.router, prefix=prefix)
app.include_router(assistant.router, prefix=prefix)
app.include_router(analytics.router, prefix=prefix)
app.include_router(notifications.router, prefix=prefix)
app.include_router(ws.router, prefix=prefix)
