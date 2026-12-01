"""Logged-in employer pages: dashboard, posting/editing/closing jobs, managing applicants."""
from fastapi import APIRouter, Depends, Form, Request
from sqlalchemy.orm import Session
from constants import APPLICATION_STATUSES, JOB_CLOSED, JOB_OPEN, JOB_TYPES
from database import get_db
from deps import get_current_employer
from models import Application, Candidate, Employee
from security import csrf_protect, flash
from services import applications as application_service
from services import jobs as job_service
from web import redirect, render
router = APIRouter(prefix="/employer", dependencies=[Depends(csrf_protect)])

def _job_form(request, *, job=None, form=None, message=None, status_code=200):
    editing = job is not None
    return render(request, "post_job.html", {
        "job": job, "form": form or {}, "message": message, "job_types": JOB_TYPES,
        "form_action": f"/employer/job/{job.job_id}/edit" if editing else "/employer/post-job",
        "heading": "Edit job" if editing else "Post a new job",
        "submit_label": "Save changes" if editing else "Publish job",
    }, status_code)

@router.get("/dashboard")
def dashboard(request: Request, employee: Employee = Depends(get_current_employer),
              db: Session = Depends(get_db)):
    jobs, counts = job_service.employer_jobs(db, employee.employee_id)
    return render(request, "employer_dashboard.html", {
        "employee": employee, "jobs": jobs, "applicant_counts": counts,
        "total_jobs": len(jobs), "total_applications": sum(counts.values()),
    })

@router.get("/post-job")
def post_job_page(request: Request, employee: Employee = Depends(get_current_employer)):
    return _job_form(request)

@router.post("/post-job")
def post_job(request: Request, title: str = Form(...), description: str = Form(...),
             location: str = Form(...), job_type: str = Form(...), salary: str = Form(...),
             employee: Employee = Depends(get_current_employer), db: Session = Depends(get_db)):
    fields, error = job_service.clean_job_form(title, description, location, job_type, salary)
    if error:
        return _job_form(request, form=fields, message=error, status_code=400)
    job_service.create_job(db, employee.employee_id, fields)
    flash(request, "Job published.")
    return redirect("/employer/dashboard")

def _owned_or_redirect(request, db, employee, job_id):
    job = job_service.get_owned_job(db, employee.employee_id, job_id)
    if job is None:
        flash(request, "Job not found.", "error")
    return job

@router.get("/job/{job_id}/edit")
def edit_job_page(request: Request, job_id: int, employee: Employee = Depends(get_current_employer),
                  db: Session = Depends(get_db)):
    job = _owned_or_redirect(request, db, employee, job_id)
    if job is None:
        return redirect("/employer/dashboard")
    return _job_form(request, job=job, form={
        "title": job.title, "description": job.description, "location": job.location,
        "job_type": job.job_type, "salary": job.salary,
    })

@router.post("/job/{job_id}/edit")
def edit_job(request: Request, job_id: int, title: str = Form(...), description: str = Form(...),
             location: str = Form(...), job_type: str = Form(...), salary: str = Form(...),
             employee: Employee = Depends(get_current_employer), db: Session = Depends(get_db)):
    job = _owned_or_redirect(request, db, employee, job_id)
    if job is None:
        return redirect("/employer/dashboard")
    fields, error = job_service.clean_job_form(title, description, location, job_type, salary)
    if error:
        return _job_form(request, job=job, form=fields, message=error, status_code=400)
    job_service.update_job(db, job, fields)
    flash(request, "Job updated.")
    return redirect("/employer/dashboard")

@router.post("/job/{job_id}/close")
def close_job(request: Request, job_id: int, employee: Employee = Depends(get_current_employer),
              db: Session = Depends(get_db)):
    job = _owned_or_redirect(request, db, employee, job_id)
    if job is not None:
        job_service.set_job_status(db, job, JOB_CLOSED)
        flash(request, "Job closed. It no longer appears in search and can't receive applications.")
    return redirect("/employer/dashboard")

@router.post("/job/{job_id}/reopen")
def reopen_job(request: Request, job_id: int, employee: Employee = Depends(get_current_employer),
               db: Session = Depends(get_db)):
    job = _owned_or_redirect(request, db, employee, job_id)
    if job is not None:
        job_service.set_job_status(db, job, JOB_OPEN)
        flash(request, "Job reopened.")
    return redirect("/employer/dashboard")

@router.post("/job/{job_id}/delete")
def delete_job(request: Request, job_id: int, employee: Employee = Depends(get_current_employer),
               db: Session = Depends(get_db)):
    job = _owned_or_redirect(request, db, employee, job_id)
    if job is not None:
        error = job_service.delete_job(db, job)
        flash(request, error or "Job deleted.", "error" if error else "success")
    return redirect("/employer/dashboard")

@router.get("/job/{job_id}/applications")
def job_applications(request: Request, job_id: int, employee: Employee = Depends(get_current_employer),
                     db: Session = Depends(get_db)):
    job = _owned_or_redirect(request, db, employee, job_id)
    if job is None:
        return redirect("/employer/dashboard")
    rows = db.query(Application, Candidate).join(
        Candidate, Application.candidate_id == Candidate.candidate_id
    ).filter(Application.job_id == job_id).order_by(Application.applied_on.desc()).all()
    return render(request, "employer_applications.html", {
        "job": job, "applications": rows, "statuses": APPLICATION_STATUSES,
    })

@router.post("/application/{application_id}/status")
def update_status(request: Request, application_id: int, status: str = Form(...),
                  employee: Employee = Depends(get_current_employer), db: Session = Depends(get_db)):
    application = application_service.set_status(db, employee.employee_id, application_id, status)
    if application is None:
        flash(request, "Application not found or invalid status.", "error")
        return redirect("/employer/dashboard")
    flash(request, "Application status updated.")
    return redirect(f"/employer/job/{application.job_id}/applications")
