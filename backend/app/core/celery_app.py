from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "talentpulse_ats",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
)


@celery_app.task(name="parse_resume_task")
def parse_resume_task(resume_id: int) -> dict:
    from app.database.session import SessionLocal
    from app.services.resume_service import process_resume_parsing

    db = SessionLocal()
    try:
        resume = process_resume_parsing(db, resume_id)
        return {"resume_id": resume_id, "status": resume.parsing_status if resume else "not_found"}
    finally:
        db.close()
