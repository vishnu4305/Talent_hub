import os
import re
import sys
import tempfile
from pathlib import Path

# Configure the app for testing BEFORE it is imported: throw-away SQLite, fixed secret.
_db_file = Path(tempfile.mkdtemp()) / "test.db"
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{_db_file}"
os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["SMTP_HOST"] = ""
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from fastapi.testclient import TestClient

from database import Base, engine
from main import app
from security import login_throttle


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    login_throttle.clear()
    yield


@pytest.fixture
def client():
    with TestClient(app, follow_redirects=False) as c:
        yield c


@pytest.fixture
def db():
    """A session for the tests to inspect the database with.

    MySQL's default isolation (REPEATABLE READ) would freeze this session's view of the data at
    its first query, so it would not see what the app commits afterwards. READ COMMITTED does.
    """
    from sqlalchemy.orm import Session
    bind = engine if engine.dialect.name == "sqlite" else engine.execution_options(isolation_level="READ COMMITTED")
    session = Session(bind=bind)
    yield session
    session.close()


@pytest.fixture
def sent_emails(monkeypatch):
    """Captures password-reset emails instead of sending them."""
    sent = []
    monkeypatch.setattr("routers.auth.send_email", lambda to, subject, body: sent.append((to, subject, body)))
    return sent


# ------------------------------------------------------------------ helpers
def csrf(client, path="/login"):
    html = client.get(path).text
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


def post(client, path, data=None, token_from="/login"):
    data = dict(data or {})
    data["csrf_token"] = csrf(client, token_from)
    return client.post(path, data=data)


def register_candidate(client, username="alice", password="password1", email="alice@example.com"):
    return post(client, "/register", {
        "full_name": "Alice A", "username": username, "email": email,
        "password": password, "phone": "9876543210", "skills": "python", "experience_years": "1",
    }, "/register")


def register_employer(client, username="acme", password="password1", email="hr@acme.com", company="Acme"):
    return post(client, "/employer/register", {
        "company_name": company, "username": username, "email": email,
        "password": password, "phone": "9876543210",
    }, "/employer/register")


def login_candidate(client, username="alice", password="password1"):
    return post(client, "/login", {"username": username, "password": password})


def login_employer(client, username="acme", password="password1"):
    return post(client, "/employer/login", {"username": username, "password": password}, "/employer/login")


def logout(client):
    return post(client, "/logout", {}, "/")


def new_client():
    return TestClient(app, follow_redirects=False)


def post_job(client, **overrides):
    data = {"title": "Python Developer", "description": "Build APIs", "location": "Hyderabad",
            "job_type": "Full Time", "salary": "3-5 LPA"}
    data.update(overrides)
    return post(client, "/employer/post-job", data, "/employer/post-job")
