"""Authentication dependencies: who is logged in, read from the *signed* session."""
from urllib.parse import urlencode
from fastapi import Depends, Request
from sqlalchemy.orm import Session
from database import get_db
from models import Candidate, Employee
from security import CANDIDATE_KEY, EMPLOYER_KEY

class NotAuthenticated(Exception):
    def __init__(self, login_url: str):
        self.login_url = login_url

def get_current_candidate(request: Request, db: Session = Depends(get_db)) -> Candidate:
    account_id = request.session.get(CANDIDATE_KEY)
    candidate = db.get(Candidate, account_id) if account_id else None
    if candidate is None:
        raise NotAuthenticated("/login")
    return candidate

def get_current_employer(request: Request, db: Session = Depends(get_db)) -> Employee:
    account_id = request.session.get(EMPLOYER_KEY)
    employer = db.get(Employee, account_id) if account_id else None
    if employer is None:
        raise NotAuthenticated("/employer/login")
    return employer

def require_user(request: Request, db: Session = Depends(get_db)) -> None:
    """Gate for pages that need a login but not a particular role (jobs, categories, companies).
    Visitors who are not logged in are sent to the home page with the login window open;
    after logging in they continue to the page they asked for.
    """
    candidate_id = request.session.get(CANDIDATE_KEY)
    employer_id = request.session.get(EMPLOYER_KEY)
    if (candidate_id and db.get(Candidate, candidate_id)) or (employer_id and db.get(Employee, employer_id)):
        return
    target = request.url.path + (f"?{request.url.query}" if request.url.query else "")
    raise NotAuthenticated("/?" + urlencode({"login": "required", "next": target}))
