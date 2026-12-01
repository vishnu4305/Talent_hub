"""Visitors who are not logged in may only see Home and Contact."""
import re
from urllib.parse import quote

import pytest

from models import Candidate
from conftest import (
    login_candidate, login_employer, new_client, post, post_job,
    register_candidate, register_employer,
)

OPEN_PAGES = ["/", "/contact", "/about", "/login", "/register", "/employer/login",
              "/employer/register", "/forgot-password"]
MEMBERS_ONLY = ["/jobs", "/jobs?keyword=python", "/jobs?job_type=Internship", "/job/1", "/job/999",
                "/categories", "/companies"]


def modal_html(page):
    return re.search(r'<div class="login-modal".*?>', page.text, re.S).group(0)


@pytest.mark.parametrize("path", OPEN_PAGES)
def test_open_pages_need_no_login(client, path):
    assert client.get(path).status_code == 200


@pytest.mark.parametrize("path", MEMBERS_ONLY)
def test_members_only_pages_redirect_visitors_to_the_login_window(client, path):
    r = client.get(path)
    assert r.status_code == 303
    assert r.headers["location"] == "/?login=required&next=" + quote(path, safe="")


def test_redirect_lands_on_home_with_the_window_open_and_target_remembered(client):
    r = client.get("/jobs?keyword=python")
    home = client.get(r.headers["location"])
    assert home.status_code == 200
    assert "hero" in home.text or "search-form" in home.text          # it is the home page underneath
    assert " hidden" not in modal_html(home)                           # window is open
    assert 'name="next" value="/jobs?keyword=python"' in home.text


def test_normal_home_page_has_the_window_closed_ready_for_javascript(client):
    home = client.get("/")
    assert "hidden" in modal_html(home)
    assert 'name="next" value=""' in home.text


def test_logged_in_users_get_no_login_window(client):
    register_candidate(client)
    login_candidate(client)
    assert client.get("/").text.count('id="login-modal"') == 0
    assert client.get("/jobs").status_code == 200


def test_employers_can_browse_too(client):
    register_employer(client)
    login_employer(client)
    for path in ["/jobs", "/categories", "/companies"]:
        assert client.get(path).status_code == 200, path


def test_login_sends_you_to_the_page_you_originally_wanted(client):
    register_candidate(client)
    assert client.get("/jobs?keyword=py").status_code == 303
    r = post(client, "/login", {"username": "alice", "password": "password1", "next": "/jobs?keyword=py"})
    assert r.status_code == 303 and r.headers["location"] == "/jobs?keyword=py"
    assert client.get("/jobs?keyword=py").status_code == 200


def test_login_without_next_still_goes_to_dashboard(client):
    register_candidate(client)
    assert login_candidate(client).headers["location"] == "/dashboard"


def test_employer_login_also_honours_next(client):
    register_employer(client)
    r = post(client, "/employer/login", {"username": "acme", "password": "password1", "next": "/companies"},
             "/employer/login")
    assert r.headers["location"] == "/companies"


@pytest.mark.parametrize("evil", ["//evil.com", "https://evil.com/x", "/\\evil.com", "javascript:alert(1)",
                                  "evil.com", "http:evil.com", "/jobs\r\nSet-Cookie: pwned=1"])
def test_next_cannot_be_used_as_an_open_redirect(client, evil):
    register_candidate(client)
    r = post(client, "/login", {"username": "alice", "password": "password1", "next": evil})
    assert r.headers["location"] == "/dashboard"
    assert "pwned" not in str(r.headers)
    page = client.get("/login?next=" + quote(evil, safe=""))
    assert 'name="next"' not in page.text.split('class="auth-card"')[1]   # the login page ignores it too


def test_failed_login_keeps_the_destination(client):
    register_candidate(client)
    r = post(client, "/login", {"username": "alice", "password": "wrongpass1", "next": "/categories"})
    assert r.status_code == 401
    assert 'name="next" value="/categories"' in r.text.split('class="auth-card"')[1]


def test_login_pages_pass_next_along_when_you_switch_between_candidate_and_employer(client):
    # ("/" is valid unescaped in a query string, so either spelling is correct)
    assert re.search(r'href="/employer/login\?next=(/|%2F)jobs"', client.get("/login?next=/jobs").text)
    assert re.search(r'href="/login\?next=(/|%2F)jobs"', client.get("/employer/login?next=/jobs").text)


def test_a_cookie_for_a_deleted_account_does_not_unlock_the_pages(client, db):
    register_candidate(client)
    login_candidate(client)
    assert client.get("/jobs").status_code == 200
    db.query(Candidate).delete()
    db.commit()
    assert client.get("/jobs").status_code == 303


def test_logging_out_closes_the_pages_again(client):
    register_candidate(client)
    login_candidate(client)
    post(client, "/logout", {}, "/")
    assert client.get("/jobs").status_code == 303


def test_job_pages_are_hidden_even_when_the_job_exists(client):
    register_employer(client)
    login_employer(client)
    post_job(client)
    anon = new_client()
    r = anon.get("/job/1")
    assert r.status_code == 303 and "Python Developer" not in r.text
    assert "Python Developer" not in anon.get("/jobs").text


def test_static_files_stay_public(client):
    assert client.get("/static/css/style.css").status_code == 200
    assert client.get("/static/js/app.js").status_code == 200
