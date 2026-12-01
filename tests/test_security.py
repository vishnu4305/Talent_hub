"""The security holes from the original version must stay closed."""
import re

import pytest

from models import Candidate, PasswordReset
from conftest import (
    login_candidate, login_employer, logout, new_client, post, post_job,
    register_candidate, register_employer,
)


# ---- 1. login state can no longer be forged
def test_forged_old_style_cookies_do_not_log_you_in(client):
    register_employer(client)
    register_candidate(client)
    attacker = new_client()
    attacker.cookies.set("employee_id", "1")
    attacker.cookies.set("candidate_id", "1")
    assert attacker.get("/employer/dashboard").headers["location"] == "/employer/login"
    assert attacker.get("/dashboard").headers["location"] == "/login"


def test_tampered_session_cookie_is_rejected(client):
    register_candidate(client)
    login_candidate(client)
    assert client.get("/dashboard").status_code == 200
    cookie = client.cookies.get("th_session")
    client.cookies.set("th_session", cookie[:-3] + ("AAA" if not cookie.endswith("AAA") else "BBB"))
    assert client.get("/dashboard").status_code == 303


def test_session_cookie_is_httponly_and_samesite(client):
    register_candidate(client)
    r = login_candidate(client)
    header = r.headers["set-cookie"].lower()
    assert "httponly" in header and "samesite=lax" in header


def test_employer_cannot_open_candidate_pages_and_vice_versa(client):
    register_employer(client)
    login_employer(client)
    assert client.get("/dashboard").headers["location"] == "/login"
    other = new_client()
    register_candidate(other)
    login_candidate(other)
    assert other.get("/employer/dashboard").headers["location"] == "/employer/login"


# ---- 2. the unauthenticated JSON API is gone
@pytest.mark.parametrize("method,path", [
    ("get", "/view_jobs"), ("get", "/view_applications"), ("post", "/apply_for_job"),
    ("post", "/add_job"), ("post", "/update_application_status"), ("post", "/login_candidate"),
    ("get", "/tracker/my_jobs"), ("post", "/tracker/add"), ("get", "/docs"), ("get", "/openapi.json"),
])
def test_old_json_api_routes_no_longer_exist(client, method, path):
    assert getattr(client, method)(path).status_code in (404, 405)


# ---- 3. CSRF
def test_post_without_csrf_token_is_blocked(client):
    register_candidate(client)
    r = client.post("/login", data={"username": "alice", "password": "password1"})
    assert r.status_code == 403


def test_post_with_wrong_csrf_token_is_blocked(client):
    client.get("/login")
    r = client.post("/login", data={"username": "alice", "password": "password1", "csrf_token": "nope"})
    assert r.status_code == 403


def test_logout_requires_post(client):
    register_candidate(client)
    login_candidate(client)
    assert client.get("/logout").status_code == 405
    assert client.get("/employer/logout").status_code in (404, 405)
    assert client.get("/dashboard").status_code == 200  # still logged in
    assert logout(client).status_code == 303
    assert client.get("/dashboard").status_code == 303


# ---- 4. passwords
def test_passwords_are_hashed_not_stored_plain(client, db):
    register_candidate(client)
    stored = db.query(Candidate).one().password
    assert stored.startswith("$argon2") and "password1" not in stored


def test_legacy_plaintext_password_still_works_and_is_upgraded(client, db):
    register_candidate(client)
    cand = db.query(Candidate).one()
    cand.password = "oldplain1"
    db.commit()
    assert login_candidate(client, password="oldplain1").headers["location"] == "/dashboard"
    db.expire_all()
    assert db.query(Candidate).one().password.startswith("$argon2")


def test_wrong_password_and_unknown_user_look_identical(client):
    register_candidate(client)
    a = login_candidate(client, password="wrongpass1")
    b = login_candidate(client, username="ghost", password="wrongpass1")
    assert a.status_code == b.status_code == 401
    assert "Invalid username or password" in a.text and "Invalid username or password" in b.text


def test_login_is_throttled_after_repeated_failures(client):
    register_candidate(client)
    for _ in range(5):
        assert login_candidate(client, password="wrongpass1").status_code == 401
    assert login_candidate(client, password="wrongpass1").status_code == 429
    assert login_candidate(client).status_code == 429  # even the right password, until the window passes


def test_weak_password_rejected_at_registration(client):
    r = register_candidate(client, password="short1")
    assert r.status_code == 400 and "8 characters" in r.text


# ---- 5. password reset
def _reset_link(sent_emails):
    body = sent_emails[-1][2]
    return re.search(r"(/reset-password\?token=[\w-]+)", body).group(1)


def test_reset_flow_end_to_end(client, sent_emails, db):
    register_candidate(client)
    r = post(client, "/forgot-password", {"role": "candidate", "email": "alice@example.com"}, "/forgot-password")
    assert r.status_code == 303
    link = _reset_link(sent_emails)
    assert client.get(link).status_code == 200

    token = link.split("token=")[1]
    row = db.query(PasswordReset).one()
    assert row.token_hash != token and token not in row.token_hash  # only a hash is stored

    done = post(client, "/reset-password",
                {"token": token, "new_password": "brandnew99", "confirm_password": "brandnew99"}, link)
    assert done.headers["location"] == "/login"
    assert login_candidate(client, password="password1").status_code == 401
    assert login_candidate(client, password="brandnew99").status_code == 303


def test_reset_token_is_single_use(client, sent_emails):
    register_candidate(client)
    post(client, "/forgot-password", {"role": "candidate", "email": "alice@example.com"}, "/forgot-password")
    link = _reset_link(sent_emails)
    token = link.split("token=")[1]
    data = {"token": token, "new_password": "brandnew99", "confirm_password": "brandnew99"}
    assert post(client, "/reset-password", data, link).status_code == 303
    assert post(client, "/reset-password", {**data, "new_password": "another123", "confirm_password": "another123"}, "/login").status_code == 400
    assert client.get(link).status_code == 400


def test_expired_reset_token_is_rejected(client, sent_emails, db):
    from datetime import timedelta
    from security import utcnow
    register_candidate(client)
    post(client, "/forgot-password", {"role": "candidate", "email": "alice@example.com"}, "/forgot-password")
    link = _reset_link(sent_emails)
    row = db.query(PasswordReset).one()
    row.expires_at = utcnow() - timedelta(minutes=1)
    db.commit()
    assert client.get(link).status_code == 400


def test_new_reset_request_invalidates_the_previous_link(client, sent_emails):
    register_candidate(client)
    post(client, "/forgot-password", {"role": "candidate", "email": "alice@example.com"}, "/forgot-password")
    first = _reset_link(sent_emails)
    post(client, "/forgot-password", {"role": "candidate", "email": "alice@example.com"}, "/forgot-password")
    assert client.get(first).status_code == 400
    assert client.get(_reset_link(sent_emails)).status_code == 200


def test_reset_request_does_not_reveal_whether_email_exists(client, sent_emails):
    register_candidate(client)
    known = post(client, "/forgot-password", {"role": "candidate", "email": "alice@example.com"}, "/forgot-password")
    unknown = post(client, "/forgot-password", {"role": "candidate", "email": "nobody@example.com"}, "/forgot-password")
    assert known.status_code == unknown.status_code == 303
    assert known.headers["location"] == unknown.headers["location"]
    assert len(sent_emails) == 1  # only the real account got an email
    assert "If an account" in client.get("/login").text


def test_username_alone_cannot_reset_a_password(client):
    # The old endpoint took username+email+new password in one go. It must be gone.
    register_candidate(client)
    post(client, "/forgot-password", {"role": "candidate", "username": "alice", "email": "alice@example.com",
                                          "new_password": "hacked1234", "confirm_password": "hacked1234"}, "/forgot-password")
    assert login_candidate(client, password="hacked1234").status_code == 401


def test_mixed_case_email_can_still_reset(client, sent_emails):
    register_candidate(client, email="Alice@Example.COM")
    post(client, "/forgot-password", {"role": "candidate", "email": "alice@example.com"}, "/forgot-password")
    assert len(sent_emails) == 1


# ---- 6. hardening details
def test_security_headers_present(client):
    r = client.get("/")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
    assert "default-src 'self'" in r.headers["content-security-policy"]


def test_message_in_url_is_not_displayed_on_the_page(client):
    register_candidate(client)
    login_candidate(client)  # /jobs is members-only, so log in first or the test proves nothing
    page = client.get("/jobs?tracker_message=pwned-by-link")
    assert page.status_code == 200 and "pwned-by-link" not in page.text
    assert "pwned-by-link" not in client.get("/tracker?message=pwned-by-link").text


def test_job_text_is_html_escaped(client):
    register_employer(client)
    login_employer(client)
    post_job(client, title="<script>alert(1)</script>")
    page = client.get("/jobs").text
    assert "<script>alert(1)</script>" not in page and "&lt;script&gt;" in page
