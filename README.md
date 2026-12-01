# TalentHub

A job portal built with FastAPI, SQLAlchemy and MySQL: candidates search and apply for jobs and track
their applications; employers post jobs and manage applicants.

## Run it

```bash
python -m venv env && source env/bin/activate        # Windows: env\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # then edit .env (DB password, SECRET_KEY)
uvicorn main:app --reload
```

Generate a `SECRET_KEY` with `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

**Existing database?** Back it up, then run the migration once:

```bash
mysql -u job -p jobportal < migrations/001_security_and_integrity.sql
```

## Project layout

```
main.py            app setup: middleware, security headers, error pages, routers
config.py          settings from .env
database.py        engine, session, Base
models.py          tables
security.py        password hashing, signed sessions, CSRF, flash messages, login throttle
deps.py            "who is logged in" dependencies
routers/           public.py  auth.py  candidate.py  employer.py   (HTTP only)
services/          accounts.py jobs.py applications.py tracker.py  (business rules)
templates/ static/ migrations/ tests/
```

## Who can see what

Visitors who are not logged in can open **Home, Contact (which now includes About), and the login /
register pages** only. Jobs, job details, Categories and Companies need a login (candidate or employer).
Clicking one of them opens a login window on top of the page; typing the address by hand lands on the home
page with the same window open. After logging in you continue to the page you asked for. This is enforced
on the server (`deps.require_user`), not just hidden in the menu.

## Frontend notes

Plain HTML/CSS/Jinja plus one dependency-free script, `static/js/app.js`. Every feature is progressive:
the site still works with JavaScript off. (The Content-Security-Policy blocks inline scripts and styles,
so behaviour lives in that file and hooks onto `data-*` attributes in the templates.)

- **Jobs:** instant filter, job-type chips, sort, "show more" paging, relative "Posted 3 days ago" + New badge
- **Tracker:** List / Board toggle; drag cards between columns (or use the "Move to" menu). Jobs applied for
  on TalentHub are locked, because the employer controls their status.
- **Applicants:** search, status chips, skill chips; "Update Status" enables only after a change
- **Motion (CSS only):** page/hero fade-in, cards rising in with a small stagger, button lift/press, sliding nav underline, sliding notices, loading spinner. Everything is switched off automatically for visitors with "reduce motion" enabled.
- **Forms:** show/hide password, strength meter, character counters, double-submit protection, dismissible messages

## Security notes

- Login uses a **signed** session cookie (`th_session`, HttpOnly, SameSite=Lax). Set
  `SESSION_HTTPS_ONLY=true` in production.
- Every POST form carries a CSRF token; logout is a POST.
- The old unauthenticated JSON routes (`/view_jobs`, `/apply_for_job`, `/tracker/*`, ...) were removed;
  the HTML pages do everything they did.
- The login throttle is in-memory (per process). Behind a reverse proxy, make sure the real client IP
  is forwarded, and consider proxy-level rate limiting for production.
- Old plain-text passwords still work once and are upgraded to Argon2 on login. After your users have
  logged in, you can delete the legacy branch in `security.verify_password`.
