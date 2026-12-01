# TalentHub – Job Portal

A full-stack job portal built using **FastAPI, SQLAlchemy, MySQL, HTML, CSS, and Jinja2**.

TalentHub connects candidates with employers through a platform where candidates can discover jobs, submit applications, and track their application progress, while employers can publish job openings and manage applicants.

## Features

### Candidate Features
- Register and log in securely.
- Browse available jobs and view job details.
- Search and filter jobs instantly.
- Filter jobs by job type.
- Sort jobs and load additional results.
- Apply for jobs.
- Track application status using List and Board views.

### Employer Features
- Register and log in securely.
- Post and manage job openings.
- View applicants for posted jobs.
- Search applicants.
- Filter applicants by application status and skills.
- Update application statuses.

### User Experience
- Responsive HTML, CSS, and Jinja2 frontend.
- Progressive enhancement with dependency-free JavaScript.
- Login modal for protected pages.
- Relative job-posting dates and New badges.
- CSS-based animations and transitions.
- Password visibility toggle and password-strength meter.
- Character counters and dismissible notifications.
- Double-submit protection for forms.
- Respects the user's reduced-motion preference.

## Technology Stack

| Layer | Technologies |
|---|---|
| Backend | Python, FastAPI |
| ORM | SQLAlchemy |
| Database | MySQL |
| Frontend | HTML, CSS, Jinja2 |
| JavaScript | Vanilla JavaScript |
| Authentication | Signed session cookies |
| Password Security | Argon2 |
| Security | CSRF protection, security headers |
| Testing | Pytest |

## Project Architecture

The project follows a modular structure that separates HTTP routes, business logic, database operations, and security functionality.

### Main Components

- **main.py:** Application setup, middleware, security headers, error pages, and router registration.
- **config.py:** Loads application settings from environment variables.
- **database.py:** SQLAlchemy engine, database sessions, and Base configuration.
- **models.py:** Database table definitions.
- **security.py:** Password hashing, signed sessions, CSRF protection, flash messages, and login throttling.
- **deps.py:** Authentication and authorization dependencies.
- **routers/:** Handles HTTP requests and application routes.
- **services/:** Contains business logic for accounts, jobs, applications, and tracking.
- **templates/:** Jinja2 HTML templates.
- **static/:** CSS, JavaScript, and other static assets.
- **migrations/:** Database migration scripts.
- **tests/:** Application tests.

## Access Control

TalentHub uses server-side authentication and authorization.

Visitors who are not logged in can access:
- Home
- Contact (including About)
- Login and Registration pages

The following sections require authentication:
- Jobs
- Job Details
- Categories
- Companies

When a visitor attempts to access a protected page, a login window appears. Direct access to a protected URL redirects to the home page with the login window open.

After successful login, users continue to the page they originally requested.

Access restrictions are enforced on the server using `deps.require_user`, rather than relying only on frontend visibility.

## Application Functionality

### Job Management
- Instant job filtering.
- Job-type filter chips.
- Job sorting.
- Show-more pagination.
- Relative posting dates.
- New job indicators.

### Application Tracking
- List and Board views.
- Drag-and-drop status updates.
- Alternative status updates through the Move to menu.
- Applications submitted through TalentHub are locked from candidate-side status changes because employers control their status.

### Applicant Management
- Search applicants.
- Filter by application status.
- Filter by skills.
- Enable Update Status only when a status change has been made.

## Security Implementation

Security is an important part of TalentHub's backend architecture.

- **Password Hashing:** Passwords are hashed using Argon2.
- **Signed Sessions:** Authentication uses a signed session cookie named `th_session`.
- **HttpOnly Cookies:** Session cookies are protected against JavaScript access.
- **SameSite Protection:** Session cookies use `SameSite=Lax`.
- **CSRF Protection:** Every POST form includes a CSRF token.
- **Secure Logout:** Logout requests use POST.
- **Login Throttling:** In-memory login throttling helps limit repeated login attempts.
- **Security Headers:** Security headers and middleware are configured in the application.
- **Legacy Password Upgrade:** Existing plain-text passwords can be verified once and upgraded to Argon2 after successful login.

The old unauthenticated JSON endpoints, including `/view_jobs`, `/apply_for_job`, and `/tracker/*`, have been removed. Their functionality is handled through the authenticated HTML application.

## Installation and Setup

### 1. Clone the Repository

```bash
git clone YOUR_REPOSITORY_URL
cd TalentHub
```

Replace `YOUR_REPOSITORY_URL` with your Git repository URL.

### 2. Create a Virtual Environment

**Windows:**

```bash
python -m venv env
env\Scripts\activate
```

**Linux / macOS:**

```bash
python -m venv env
source env/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Copy the example environment file.

**Windows:**

```bash
copy .env.example .env
```

**Linux / macOS:**

```bash
cp .env.example .env
```

Update `.env` with your database credentials, `SECRET_KEY`, and other required application settings.

Generate a secure secret key:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

### 5. Configure the Database

Create or configure the MySQL database and user according to your application settings.

**Existing database:** Back up the database before applying the migration.

Run the migration once:

```bash
mysql -u job -p jobportal < migrations/001_security_and_integrity.sql
```

### 6. Run the Application

```bash
uvicorn main:app --reload
```

Open the application in your browser:

```text
http://127.0.0.1:8000
```

## Frontend Architecture

The frontend uses plain HTML, CSS, Jinja2 templates, and a dependency-free JavaScript file:

```text
static/js/app.js
```

JavaScript functionality uses `data-*` attributes in templates rather than inline scripts.

The application also supports progressive enhancement, allowing core functionality to remain available when JavaScript is disabled.

The Content Security Policy blocks inline scripts and styles, so frontend behavior is maintained in external files.

## Production Considerations

Before deploying TalentHub:

- Set `SESSION_HTTPS_ONLY=true` to enable secure session cookies over HTTPS.
- Configure a strong and unique `SECRET_KEY`.
- Use HTTPS in production.
- Configure your reverse proxy to forward the real client IP correctly.
- Consider proxy-level rate limiting because the current login throttle is in-memory and operates per process.
- Back up the database before running migrations.
- After all legacy plain-text passwords have been upgraded through successful logins, remove the legacy verification branch from `security.verify_password`.

## Project Goal

TalentHub aims to provide a structured platform connecting candidates and employers through job discovery, application management, and application tracking.

The project demonstrates practical implementation of:

- REST API and backend development concepts.
- FastAPI application architecture.
- SQLAlchemy ORM and MySQL integration.
- Authentication and authorization.
- Secure session management.
- CSRF protection and password hashing.
- Database migrations and application integrity.
- Jinja2 templating and responsive frontend development.
- Modular code organization and business logic separation.

---

**TalentHub – Find opportunities that move you forward.**