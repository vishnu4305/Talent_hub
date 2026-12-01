from sqlalchemy import func
from sqlalchemy.orm import Session
from constants import JOB_CLOSED, JOB_OPEN, JOB_TYPES, MAX_LOCATION, MAX_SALARY, MAX_TITLE
from models import Application, Employee, Job, TrackedJob

def clean_job_form(title: str, description: str, location: str, job_type: str, salary: str):
    """Returns (cleaned_fields, error_or_None)."""
    data = {
        "title": title.strip(), "description": description.strip(),
        "location": location.strip(), "job_type": job_type.strip(), "salary": salary.strip(),
    }
    if not data["title"]:
        return data, "Job title is required."
    if len(data["title"]) > MAX_TITLE:
        return data, f"Job title must be {MAX_TITLE} characters or fewer."
    if not data["description"]:
        return data, "Job description is required."
    if not data["location"]:
        return data, "Location is required."
    if len(data["location"]) > MAX_LOCATION:
        return data, f"Location must be {MAX_LOCATION} characters or fewer."
    if data["job_type"] not in JOB_TYPES:
        return data, "Please choose a valid job type."
    if not data["salary"]:
        return data, "Salary is required."
    if len(data["salary"]) > MAX_SALARY:
        return data, f"Salary must be {MAX_SALARY} characters or fewer (e.g. 3-5 LPA)."
    return data, None

def search_open_jobs(db: Session, keyword="", location="", job_type="", company=""):
    """Open jobs with company name, newest first."""
    query = db.query(Job, Employee.company_name).join(
        Employee, Job.employee_id == Employee.employee_id
    ).filter(Job.status == JOB_OPEN)
    keyword = keyword.strip()
    if keyword:
        query = query.filter(
            Job.title.icontains(keyword, autoescape=True)
            | Job.description.icontains(keyword, autoescape=True)
        )
    if location.strip():
        query = query.filter(Job.location.icontains(location.strip(), autoescape=True))
    if job_type.strip():
        query = query.filter(Job.job_type == job_type.strip())
    if company.strip():
        query = query.filter(Employee.company_name == company.strip())
    return query.order_by(Job.posted_on.desc(), Job.job_id.desc()).all()

def get_job_with_company(db: Session, job_id: int):
    """(Job, company_name) regardless of status, or None."""
    return db.query(Job, Employee.company_name).join(
        Employee, Job.employee_id == Employee.employee_id
    ).filter(Job.job_id == job_id).first()

def get_owned_job(db: Session, employer_id: int, job_id: int):
    return db.query(Job).filter(Job.job_id == job_id, Job.employee_id == employer_id).first()

def employer_jobs(db: Session, employer_id: int):
    """(jobs newest first, {job_id: applicant_count})."""
    jobs = db.query(Job).filter(Job.employee_id == employer_id).order_by(Job.posted_on.desc(), Job.job_id.desc()).all()
    counts = dict(
        db.query(Application.job_id, func.count()).join(Job, Application.job_id == Job.job_id)
        .filter(Job.employee_id == employer_id).group_by(Application.job_id).all()
    )
    return jobs, counts

def create_job(db: Session, employer_id: int, fields: dict) -> Job:
    job = Job(employee_id=employer_id, status=JOB_OPEN, **fields)
    db.add(job)
    db.commit()
    return job

def update_job(db: Session, job: Job, fields: dict) -> None:
    for name, value in fields.items():
        setattr(job, name, value)
    db.commit()

def set_job_status(db: Session, job: Job, status: str) -> None:
    assert status in (JOB_OPEN, JOB_CLOSED)
    job.status = status
    db.commit()

def delete_job(db: Session, job: Job):
    """Delete a job nobody has applied to. Returns an error message, or None on success.
    Candidates' wishlist entries are kept as plain tracker rows (job link removed)."""
    if db.query(Application.application_id).filter(Application.job_id == job.job_id).first():
        return "This job already has applications, so it can't be deleted. Close it instead."
    db.query(TrackedJob).filter(TrackedJob.job_id == job.job_id).update(
        {"job_id": None}, synchronize_session=False
    )
    db.delete(job)
    db.commit()
    return None
