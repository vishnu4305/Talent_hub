"""Logged-in candidate pages: dashboard, applying, and the job tracker."""
from fastapi import APIRouter, Depends, Form, Request
from sqlalchemy.orm import Session
from database import get_db
from deps import get_current_candidate
from models import Application, Candidate, Employee, Job
from security import csrf_protect, flash
from services import applications as application_service
from services import tracker as tracker_service
from web import back_or, redirect, render

router = APIRouter(dependencies=[Depends(csrf_protect)])

@router.get("/dashboard")
def dashboard(request: Request, candidate: Candidate = Depends(get_current_candidate),
              db: Session = Depends(get_db)):
    applications = db.query(
        Application, Job.title, Job.location, Job.salary, Employee.company_name
    ).join(Job, Application.job_id == Job.job_id).join(
        Employee, Job.employee_id == Employee.employee_id
    ).filter(Application.candidate_id == candidate.candidate_id).order_by(
        Application.applied_on.desc()
    ).all()
    summary, total = tracker_service.summary_for(db, candidate.candidate_id)
    return render(request, "dashboard.html", {
        "candidate": candidate, "applications": applications,
        "total_applications": len(applications),
        "tracker_summary": summary, "total_tracked": total,
    })

@router.post("/job/{job_id}/apply")
def apply(request: Request, job_id: int, candidate: Candidate = Depends(get_current_candidate),
          db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if job is None:
        flash(request, "That job no longer exists.", "error")
        return redirect("/jobs")
    message, category = application_service.apply_to_job(db, candidate.candidate_id, job)
    flash(request, message, category)
    return redirect(f"/job/{job_id}")

@router.get("/tracker")
def tracker_page(request: Request, status: str = "",
                 candidate: Candidate = Depends(get_current_candidate), db: Session = Depends(get_db)):
    summary, total = tracker_service.summary_for(db, candidate.candidate_id)
    return render(request, "tracker.html", {
        "tracked_jobs": tracker_service.list_for(db, candidate.candidate_id, status),
        "summary": summary, "total_tracked": total, "selected_status": status,
    })

@router.post("/my-tracker/save/{job_id}")
def save_job(request: Request, job_id: int, candidate: Candidate = Depends(get_current_candidate),
             db: Session = Depends(get_db)):
    message, category = tracker_service.toggle_wishlist(db, candidate.candidate_id, job_id)
    flash(request, message, category)
    return redirect(back_or(request, "/jobs"))

@router.post("/my-tracker/add-external")
def add_external(request: Request, company: str = Form(...), role: str = Form(...),
                 source: str = Form("Manual"), notes: str = Form(""),
                 candidate: Candidate = Depends(get_current_candidate), db: Session = Depends(get_db)):
    message, category = tracker_service.add_external(db, candidate.candidate_id, company, role, source, notes)
    flash(request, message, category)
    return redirect("/tracker")

@router.post("/my-tracker/update/{tracked_id}")
def update_item(request: Request, tracked_id: int, status: str = Form(...), notes: str = Form(""),
                candidate: Candidate = Depends(get_current_candidate), db: Session = Depends(get_db)):
    message, category = tracker_service.update_item(db, candidate.candidate_id, tracked_id, status, notes)
    flash(request, message, category)
    return redirect("/tracker")

@router.post("/my-tracker/delete/{tracked_id}")
def delete_item(request: Request, tracked_id: int,
                candidate: Candidate = Depends(get_current_candidate), db: Session = Depends(get_db)):
    message, category = tracker_service.delete_item(db, candidate.candidate_id, tracked_id)
    flash(request, message, category)
    return redirect("/tracker")
