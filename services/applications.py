from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from constants import APPLICATION_STATUSES, JOB_OPEN
from models import Application, Job
from services.tracker import sync_tracker

ALREADY_APPLIED = "You have already applied for this job."

def apply_to_job(db: Session, candidate_id: int, job: Job):
    """Returns (message, category)."""
    if job.status != JOB_OPEN:
        return "This job is closed and no longer accepting applications.", "error"
    if db.query(Application.application_id).filter(
        Application.job_id == job.job_id, Application.candidate_id == candidate_id
    ).first():
        return ALREADY_APPLIED, "error"
    db.add(Application(job_id=job.job_id, candidate_id=candidate_id, status="Applied"))
    sync_tracker(db, candidate_id, job.job_id, "Applied")
    try:
        db.commit()
    except IntegrityError:  # double-click / simultaneous request: the DB constraint caught it
        db.rollback()
        return ALREADY_APPLIED, "error"
    return "Application submitted successfully!", "success"


def set_status(db: Session, employer_id: int, application_id: int, status: str):
    """Change an application's status - only if the job belongs to this employer.
    Returns the application, or None if it doesn't exist / isn't theirs / status invalid."""
    if status not in APPLICATION_STATUSES:
        return None
    application = db.query(Application).join(Job, Application.job_id == Job.job_id).filter(
        Application.application_id == application_id, Job.employee_id == employer_id
    ).first()
    if application is None:
        return None
    application.status = status
    sync_tracker(db, application.candidate_id, application.job_id, status)
    db.commit()
    return application
