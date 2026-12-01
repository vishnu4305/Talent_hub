from sqlalchemy import (
    TIMESTAMP, Column, Date, DateTime, ForeignKey, Index, Integer, String, Text,
    UniqueConstraint, func,
)
from database import Base

class Candidate(Base):
    __tablename__ = "candidates"
    candidate_id = Column(Integer, primary_key=True, autoincrement=True)
    full_name = Column(String(100), nullable=False)
    username = Column(String(50), nullable=False, unique=True)
    password = Column(String(255), nullable=False)
    email = Column(String(100), nullable=False, unique=True)
    phone = Column(String(15))
    skills = Column(String(255))
    experience_years = Column(Integer, default=0)
    registered_on = Column(TIMESTAMP, server_default=func.now())


class Employee(Base):
    __tablename__ = "employees"
    employee_id = Column(Integer, primary_key=True, autoincrement=True)
    company_name = Column(String(100), nullable=False)
    username = Column(String(50), nullable=False, unique=True)
    password = Column(String(255), nullable=False)
    email = Column(String(100), nullable=False, unique=True)
    phone = Column(String(15))


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (Index("ix_jobs_status_posted_on", "status", "posted_on"),)
    job_id = Column(Integer, primary_key=True, autoincrement=True)
    employee_id = Column(Integer, ForeignKey("employees.employee_id"))
    title = Column(String(150), nullable=False)
    description = Column(Text)
    location = Column(String(100))
    job_type = Column(String(50), default="Full Time")
    salary = Column(String(20))
    status = Column(String(10), default="Open")  # "Open" or "Closed"
    posted_on = Column(TIMESTAMP, server_default=func.now())


class Application(Base):
    __tablename__ = "applications"
    # A candidate can apply to a job only once - enforced by the database,
    # so a double-click or two simultaneous requests cannot create duplicates.
    __table_args__ = (
        UniqueConstraint("job_id", "candidate_id", name="uq_application_job_candidate"),
    )
    application_id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(Integer, ForeignKey("jobs.job_id"), nullable=False)
    candidate_id = Column(Integer, ForeignKey("candidates.candidate_id"), nullable=False)
    status = Column(String(50), default="Applied")
    applied_on = Column(TIMESTAMP, server_default=func.now())


class TrackedJob(Base):
    __tablename__ = "tracked_jobs"
    tracked_id = Column(Integer, primary_key=True, autoincrement=True)
    candidate_id = Column(Integer, ForeignKey("candidates.candidate_id"), nullable=False)
    job_id = Column(Integer, ForeignKey("jobs.job_id"), nullable=True)  # NULL for external jobs
    company = Column(String(100), nullable=False)
    role = Column(String(100), nullable=False)
    source = Column(String(50), default="Manual")
    status = Column(String(20), nullable=False, default="Wishlist")
    applied_date = Column(Date)
    notes = Column(String(500))


class PasswordReset(Base):
    """One-time password reset tokens. Only a SHA-256 hash of the token is stored,
    so a database leak does not hand out working reset links."""

    __tablename__ = "password_resets"
    reset_id = Column(Integer, primary_key=True, autoincrement=True)
    role = Column(String(10), nullable=False)  # "candidate" or "employer"
    account_id = Column(Integer, nullable=False)
    token_hash = Column(String(64), nullable=False, unique=True)
    expires_at = Column(DateTime, nullable=False)
    used_at = Column(DateTime)
    created_at = Column(TIMESTAMP, server_default=func.now())
