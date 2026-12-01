"""Job lifecycle (post / edit / close / reopen / delete), applying, tracker sync, ownership."""
import pytest
from sqlalchemy.exc import IntegrityError

from models import Application, Job, TrackedJob
from conftest import (
    login_candidate, login_employer, new_client, post, post_job,
    register_candidate, register_employer,
)


@pytest.fixture
def world(client):
    """employer 'acme' with one open job, plus a registered (not logged-in) candidate."""
    register_employer(client)
    register_candidate(client)
    login_employer(client)
    post_job(client)
    cand = new_client()
    login_candidate(cand)
    return client, cand  # client = employer session, cand = candidate session


def job_id(db):
    return db.query(Job).first().job_id


# ---------------------------------------------------------------- applying
def test_apply_creates_one_application_and_tracker_row(world, db):
    emp, cand = world
    jid = job_id(db)
    r = post(cand, f"/job/{jid}/apply", {}, f"/job/{jid}")
    assert r.headers["location"] == f"/job/{jid}"
    assert db.query(Application).count() == 1
    tracked = db.query(TrackedJob).one()
    assert (tracked.status, tracked.source, tracked.company) == ("Applied", "Portal", "Acme")


def test_double_apply_does_not_duplicate(world, db):
    emp, cand = world
    jid = job_id(db)
    post(cand, f"/job/{jid}/apply", {}, f"/job/{jid}")
    post(cand, f"/job/{jid}/apply", {}, f"/job/{jid}")
    assert db.query(Application).count() == 1
    assert "already applied" in cand.get(f"/job/{jid}").text


def test_database_itself_rejects_duplicate_applications(world, db):
    emp, cand = world
    jid = job_id(db)
    post(cand, f"/job/{jid}/apply", {}, f"/job/{jid}")
    cid = db.query(Application).one().candidate_id
    db.add(Application(job_id=jid, candidate_id=cid, status="Applied"))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_apply_requires_candidate_login(world, db):
    emp, cand = world
    anon = new_client()
    anon.get("/login")
    r = post(anon, f"/job/{job_id(db)}/apply", {}, "/login")
    assert r.headers["location"] == "/login"
    assert db.query(Application).count() == 0


# ------------------------------------------------- employer status -> tracker
def test_employer_status_change_syncs_candidate_tracker(world, db):
    emp, cand = world
    jid = job_id(db)
    post(cand, f"/job/{jid}/apply", {}, f"/job/{jid}")
    aid = db.query(Application).one().application_id
    r = post(emp, f"/employer/application/{aid}/status", {"status": "Shortlisted"}, "/employer/dashboard")
    assert r.headers["location"] == f"/employer/job/{jid}/applications"
    db.expire_all()
    assert db.query(Application).one().status == "Shortlisted"
    assert db.query(TrackedJob).one().status == "Interview"


def test_invalid_application_status_is_rejected(world, db):
    emp, cand = world
    jid = job_id(db)
    post(cand, f"/job/{jid}/apply", {}, f"/job/{jid}")
    aid = db.query(Application).one().application_id
    post(emp, f"/employer/application/{aid}/status", {"status": "Super Hired"}, "/employer/dashboard")
    db.expire_all()
    assert db.query(Application).one().status == "Applied"


# ------------------------------------------------------ ownership (IDOR)
def test_other_employer_cannot_view_change_or_close_my_job(world, db):
    emp, cand = world
    jid = job_id(db)
    post(cand, f"/job/{jid}/apply", {}, f"/job/{jid}")
    aid = db.query(Application).one().application_id

    rival = new_client()
    register_employer(rival, username="rival", email="hr@rival.com", company="Rival")
    login_employer(rival, username="rival")

    assert rival.get(f"/employer/job/{jid}/applications").headers["location"] == "/employer/dashboard"
    assert rival.get(f"/employer/job/{jid}/edit").headers["location"] == "/employer/dashboard"
    post(rival, f"/employer/application/{aid}/status", {"status": "Rejected"}, "/employer/dashboard")
    post(rival, f"/employer/job/{jid}/close", {}, "/employer/dashboard")
    post(rival, f"/employer/job/{jid}/delete", {}, "/employer/dashboard")
    post(rival, f"/employer/job/{jid}/edit", {"title": "Hacked", "description": "x", "location": "x",
                                              "job_type": "Full Time", "salary": "1"}, "/employer/dashboard")
    db.expire_all()
    job = db.query(Job).one()
    assert (job.title, job.status) == ("Python Developer", "Open")
    assert db.query(Application).one().status == "Applied"


# --------------------------------------------------------- close / reopen
def test_closed_job_hidden_from_search_but_page_still_opens(world, db):
    emp, cand = world
    jid = job_id(db)
    post(emp, f"/employer/job/{jid}/close", {}, "/employer/dashboard")
    assert "Python Developer" not in cand.get("/jobs").text
    page = cand.get(f"/job/{jid}")
    assert page.status_code == 200 and "closed" in page.text.lower()
    assert 'action="/job/%d/apply"' % jid not in page.text  # no Apply button


def test_cannot_apply_or_save_a_closed_job(world, db):
    emp, cand = world
    jid = job_id(db)
    post(emp, f"/employer/job/{jid}/close", {}, "/employer/dashboard")
    post(cand, f"/job/{jid}/apply", {}, "/jobs")
    post(cand, f"/my-tracker/save/{jid}", {}, "/jobs")
    assert db.query(Application).count() == 0 and db.query(TrackedJob).count() == 0


def test_candidate_who_applied_can_still_see_closed_job(world, db):
    emp, cand = world
    jid = job_id(db)
    post(cand, f"/job/{jid}/apply", {}, f"/job/{jid}")
    post(emp, f"/employer/job/{jid}/close", {}, "/employer/dashboard")
    assert cand.get(f"/job/{jid}").status_code == 200
    assert "Applied" in cand.get(f"/job/{jid}").text


def test_reopen_makes_job_searchable_again(world, db):
    emp, cand = world
    jid = job_id(db)
    post(emp, f"/employer/job/{jid}/close", {}, "/employer/dashboard")
    post(emp, f"/employer/job/{jid}/reopen", {}, "/employer/dashboard")
    assert "Python Developer" in cand.get("/jobs").text


def test_removing_a_saved_closed_job_from_wishlist_still_works(world, db):
    emp, cand = world
    jid = job_id(db)
    post(cand, f"/my-tracker/save/{jid}", {}, "/jobs")
    post(emp, f"/employer/job/{jid}/close", {}, "/employer/dashboard")
    post(cand, f"/my-tracker/save/{jid}", {}, "/jobs")
    assert db.query(TrackedJob).count() == 0


# ------------------------------------------------------------ edit / delete
def test_edit_job_updates_fields(world, db):
    emp, cand = world
    jid = job_id(db)
    assert emp.get(f"/employer/job/{jid}/edit").status_code == 200
    r = post(emp, f"/employer/job/{jid}/edit", {"title": "Senior Python Dev", "description": "New desc",
             "location": "Pune", "job_type": "Contract", "salary": "8-10 LPA"}, f"/employer/job/{jid}/edit")
    assert r.headers["location"] == "/employer/dashboard"
    db.expire_all()
    job = db.query(Job).one()
    assert (job.title, job.location, job.job_type) == ("Senior Python Dev", "Pune", "Contract")


@pytest.mark.parametrize("field,value,fragment", [
    ("title", "   ", "title is required"),
    ("salary", "x" * 21, "20 characters"),
    ("job_type", "Hacker", "valid job type"),
    ("location", "   ", "Location is required"),
])
def test_job_form_validation(world, db, field, value, fragment):
    emp, cand = world
    r = post_job(emp, **{field: value})
    assert r.status_code == 400 and fragment in r.text
    assert db.query(Job).count() == 1


def test_failed_edit_keeps_what_the_employer_typed(world, db):
    emp, cand = world
    jid = job_id(db)
    r = post(emp, f"/employer/job/{jid}/edit", {"title": "Typed title", "description": "d", "location": "L",
             "job_type": "Full Time", "salary": "y" * 30}, f"/employer/job/{jid}/edit")
    assert r.status_code == 400 and "Typed title" in r.text


def test_delete_job_without_applications_detaches_wishlists(world, db):
    emp, cand = world
    jid = job_id(db)
    post(cand, f"/my-tracker/save/{jid}", {}, "/jobs")
    post(emp, f"/employer/job/{jid}/delete", {}, "/employer/dashboard")
    assert db.query(Job).count() == 0
    kept = db.query(TrackedJob).one()
    assert kept.job_id is None and kept.role == "Python Developer"


def test_cannot_delete_job_that_has_applications(world, db):
    emp, cand = world
    jid = job_id(db)
    post(cand, f"/job/{jid}/apply", {}, f"/job/{jid}")
    post(emp, f"/employer/job/{jid}/delete", {}, "/employer/dashboard")
    assert db.query(Job).count() == 1
    assert "already has applications" in emp.get("/employer/dashboard").text


def test_dashboard_shows_applicant_counts_and_status(world, db):
    emp, cand = world
    jid = job_id(db)
    post(cand, f"/job/{jid}/apply", {}, f"/job/{jid}")
    page = emp.get("/employer/dashboard").text
    assert "1 applicant(s)" in page and "Open" in page


# -------------------------------------------------------------- tracker
def test_external_tracker_entries_and_isolation(world, db):
    emp, cand = world
    post(cand, "/my-tracker/add-external", {"company": "Zoho", "role": "SDE", "source": "Indeed", "notes": "n"}, "/tracker")
    tid = db.query(TrackedJob).one().tracked_id
    post(cand, f"/my-tracker/update/{tid}", {"status": "Interview", "notes": "round 1"}, "/tracker")
    db.expire_all()
    assert db.query(TrackedJob).one().status == "Interview"

    other = new_client()
    register_candidate(other, username="bob", email="bob@example.com")
    login_candidate(other, username="bob")
    post(other, f"/my-tracker/delete/{tid}", {}, "/tracker")
    post(other, f"/my-tracker/update/{tid}", {"status": "Offer", "notes": ""}, "/tracker")
    db.expire_all()
    assert db.query(TrackedJob).one().status == "Interview"


def test_registration_validation(client):
    register_candidate(client)
    assert "already taken" in register_candidate(client, email="other@example.com").text
    assert "already registered" in register_candidate(client, username="alice2").text
    assert register_candidate(client, username="bad name!", email="x@example.com").status_code == 400
    assert register_candidate(client, username="carol", email="not-an-email").status_code == 400


def test_public_pages_render(client):
    register_employer(client)
    login_employer(client)
    post_job(client)
    for path in ["/", "/jobs", "/categories", "/companies", "/about", "/contact", "/login", "/register",
                 "/employer/login", "/employer/register", "/forgot-password", "/nonexistent"]:
        assert client.get(path).status_code in (200, 404), path
    assert client.get("/jobs?keyword=100%25_").status_code == 200  # LIKE wildcards are escaped
