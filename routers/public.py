"""Open to everyone: home, about, contact. Everything else here needs a login (see require_user)."""
from fastapi import APIRouter, Depends, Request
from sqlalchemy import func
from sqlalchemy.orm import Session
from constants import JOB_OPEN, JOB_TYPES
from database import get_db
from deps import require_user
from models import Application, Candidate, Employee, Job, TrackedJob
from security import CANDIDATE_KEY, csrf_protect
from services import jobs as job_service
from web import render
router = APIRouter(dependencies=[Depends(csrf_protect)])

def _candidate_job_ids(db: Session, request: Request):
    """(applied_job_ids, saved_job_ids) for the logged-in candidate, else empty sets."""
    candidate_id = request.session.get(CANDIDATE_KEY)
    if not candidate_id:
        return set(), set()
    applied = {r[0] for r in db.query(Application.job_id).filter(Application.candidate_id == candidate_id)}
    saved = {r[0] for r in db.query(TrackedJob.job_id).filter(
        TrackedJob.candidate_id == candidate_id, TrackedJob.job_id.isnot(None),
        TrackedJob.status == "Wishlist")}
    return applied, saved

@router.get("/")
def home(request: Request, db: Session = Depends(get_db)):
    latest = job_service.search_open_jobs(db)[:6]
    return render(request, "index.html", {
        "jobs": latest,
        "total_jobs": db.query(func.count(Job.job_id)).filter(Job.status == JOB_OPEN).scalar(),
        "total_candidates": db.query(func.count(Candidate.candidate_id)).scalar(),
        "total_companies": db.query(func.count(Employee.employee_id)).scalar(),
    })

@router.get("/jobs", dependencies=[Depends(require_user)])
def jobs_page(request: Request, db: Session = Depends(get_db), keyword: str = "",
              location: str = "", job_type: str = "", company: str = ""):
    applied_ids, saved_ids = _candidate_job_ids(db, request)
    return render(request, "jobs.html", {
        "jobs": job_service.search_open_jobs(db, keyword, location, job_type, company),
        "keyword": keyword, "location": location, "job_type": job_type, "company": company,
        "applied_job_ids": applied_ids, "saved_job_ids": saved_ids,
    })

@router.get("/job/{job_id}", dependencies=[Depends(require_user)])
def job_details(request: Request, job_id: int, db: Session = Depends(get_db)):
    row = job_service.get_job_with_company(db, job_id)
    if row is None:
        return render(request, "job_details.html", {"job": None, "message": "Job not found."}, 404)
    job, company_name = row
    applied_ids, saved_ids = _candidate_job_ids(db, request)
    return render(request, "job_details.html", {
        "job": job, "company_name": company_name, "message": None,
        "already_applied": job_id in applied_ids, "is_saved": job_id in saved_ids,
        "is_closed": job.status != JOB_OPEN,
    })

@router.get("/categories", dependencies=[Depends(require_user)])
def categories(request: Request, db: Session = Depends(get_db)):
    rows = db.query(Job.job_type, func.count(Job.job_id)).filter(Job.status == JOB_OPEN).group_by(Job.job_type).all()
    counts = {job_type: total for job_type, total in rows if job_type}
    names = list(JOB_TYPES) + sorted(t for t in counts if t not in JOB_TYPES)
    return render(request, "categories.html", {
        "categories": [{"name": n, "open_jobs": counts.get(n, 0)} for n in names]
    })

@router.get("/companies", dependencies=[Depends(require_user)])
def companies(request: Request, db: Session = Depends(get_db)):
    rows = db.query(Employee.company_name, func.count(Job.job_id)).outerjoin(
        Job, (Job.employee_id == Employee.employee_id) & (Job.status == JOB_OPEN)
    ).group_by(Employee.employee_id, Employee.company_name).all()
    items = sorted(
        [{"name": name, "open_jobs": total} for name, total in rows],
        key=lambda c: (-c["open_jobs"], c["name"].lower()),
    )
    return render(request, "companies.html", {"companies": items})

@router.get("/about")
def about(request: Request):
    return render(request, "about.html")

@router.get("/contact")
def contact(request: Request):
    return render(request, "contact.html")
