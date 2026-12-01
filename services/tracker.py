"""Candidate job tracker (Wishlist -> Applied -> Interview -> Offer / Rejected)."""
from datetime import date
from sqlalchemy import func
from sqlalchemy.orm import Session
from constants import JOB_OPEN, PORTAL_TO_TRACKER, TRACKER_STATUSES
from models import Application, Employee, Job, TrackedJob

def sync_tracker(db: Session, candidate_id: int, job_id: int, portal_status: str) -> None:
    """Mirror an application's status onto the candidate's tracker (creates the row if needed).
    Does not commit - the caller commits."""
    status = PORTAL_TO_TRACKER.get(portal_status)
    if status is None:
        return
    tracked = db.query(TrackedJob).filter(
        TrackedJob.candidate_id == candidate_id, TrackedJob.job_id == job_id
    ).first()
    if tracked:
        tracked.status = status
        if tracked.applied_date is None:
            tracked.applied_date = date.today()
        return
    job = db.query(Job.title, Employee.company_name).join(
        Employee, Job.employee_id == Employee.employee_id
    ).filter(Job.job_id == job_id).first()
    if job is None:
        return
    db.add(TrackedJob(
        candidate_id=candidate_id, job_id=job_id, company=job.company_name, role=job.title,
        source="Portal", status=status, applied_date=date.today(),
    ))


def summary_for(db: Session, candidate_id: int):
    """({status: count}, total_count) for the candidate's tracker."""
    rows = db.query(TrackedJob.status, func.count()).filter(
        TrackedJob.candidate_id == candidate_id
    ).group_by(TrackedJob.status).all()
    summary = {s: 0 for s in TRACKER_STATUSES}
    for status, count in rows:
        if status in summary:
            summary[status] = count
    return summary, sum(count for _, count in rows)


def list_for(db: Session, candidate_id: int, status: str = ""):
    query = db.query(TrackedJob).filter(TrackedJob.candidate_id == candidate_id)
    if status:
        query = query.filter(TrackedJob.status == status)
    return query.order_by(TrackedJob.tracked_id.desc()).all()


def toggle_wishlist(db: Session, candidate_id: int, job_id: int):
    """Save / un-save a portal job. Returns (message, category)."""
    job = db.get(Job, job_id)
    if job is None:
        return "That job no longer exists.", "error"
    if db.query(Application.application_id).filter(
        Application.candidate_id == candidate_id, Application.job_id == job_id
    ).first():
        return "You have already applied for this job.", "error"
    tracked = db.query(TrackedJob).filter(
        TrackedJob.candidate_id == candidate_id, TrackedJob.job_id == job_id
    ).first()
    if tracked:  # removing is always allowed, even if the job has since closed
        db.delete(tracked)
        db.commit()
        return "Job removed from your Wishlist.", "success"
    if job.status != JOB_OPEN:
        return "This job is closed, so it can't be saved.", "error"
    company = db.query(Employee.company_name).filter(Employee.employee_id == job.employee_id).scalar()
    db.add(TrackedJob(
        candidate_id=candidate_id, job_id=job_id, company=company or "Unknown",
        role=job.title, source="Portal", status="Wishlist",
    ))
    db.commit()
    return "Job saved to your Wishlist.", "success"

def add_external(db: Session, candidate_id: int, company: str, role: str, source: str, notes: str):
    """Add a job found elsewhere. Returns (message, category)."""
    company, role, source, notes = company.strip(), role.strip(), source.strip() or "Manual", notes.strip()
    if not company or not role:
        return "Company and role are required.", "error"
    if len(company) > 100 or len(role) > 100 or len(source) > 50 or len(notes) > 500:
        return "One of the fields is too long (company/role 100, source 50, notes 500 characters).", "error"
    db.add(TrackedJob(
        candidate_id=candidate_id, company=company, role=role, source=source,
        status="Wishlist", notes=notes or None,
    ))
    db.commit()
    return "Job added to your tracker.", "success"


def update_item(db: Session, candidate_id: int, tracked_id: int, status: str, notes: str):
    """Update status/notes. Portal jobs take their status from the application, not the form."""
    if status not in TRACKER_STATUSES:
        return "Invalid status.", "error"
    if len(notes.strip()) > 500:
        return "Notes must be 500 characters or fewer.", "error"
    item = db.query(TrackedJob).filter(
        TrackedJob.tracked_id == tracked_id, TrackedJob.candidate_id == candidate_id
    ).first()
    if item is None:
        return "Tracked job not found.", "error"
    if item.job_id:
        application = db.query(Application).filter(
            Application.job_id == item.job_id, Application.candidate_id == candidate_id
        ).first()
        if application:
            item.status = PORTAL_TO_TRACKER.get(application.status, item.status)
        else:
            item.status = "Wishlist"
    else:
        item.status = status
        if status != "Wishlist" and item.applied_date is None:
            item.applied_date = date.today()
    item.notes = notes.strip() or None
    db.commit()
    return "Tracker updated.", "success"


def delete_item(db: Session, candidate_id: int, tracked_id: int):
    item = db.query(TrackedJob).filter(
        TrackedJob.tracked_id == tracked_id, TrackedJob.candidate_id == candidate_id
    ).first()
    if item:
        db.delete(item)
        db.commit()
    return "Removed from your tracker.", "success"
