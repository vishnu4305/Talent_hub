"""TalentHub - application entry point.
Run:  uvicorn main:app --reload
"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware
import config
import models  # noqa: F401  (registers the tables on Base)
from database import Base, engine
from deps import NotAuthenticated
from routers import auth, candidate, employer, public
from web import redirect, render
logging.basicConfig(level=logging.INFO)

@asynccontextmanager
async def lifespan(app: FastAPI):
    if config.AUTO_CREATE_TABLES:
        Base.metadata.create_all(bind=engine)  # only creates tables that are missing
    yield

# No /docs, /redoc or /openapi.json: this is a server-rendered site, not a public API.
app = FastAPI(title="TalentHub", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

# Login state lives in a *signed* cookie: it can't be edited or forged without SECRET_KEY.
app.add_middleware(
    SessionMiddleware,
    secret_key=config.SECRET_KEY,
    session_cookie="th_session",
    max_age=config.SESSION_MAX_AGE,
    same_site="lax",
    https_only=config.SESSION_HTTPS_ONLY,
)
app.mount("/static", StaticFiles(directory=str(config.BASE_DIR / "static")), name="static")

@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; img-src 'self' data:; base-uri 'self'; form-action 'self'; frame-ancestors 'none'",
    )
    if config.SESSION_HTTPS_ONLY:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
    return response

@app.exception_handler(NotAuthenticated)
async def not_authenticated(request: Request, exc: NotAuthenticated):
    return redirect(exc.login_url)

@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    headings = {403: "Request blocked", 404: "Page not found", 405: "Not allowed"}
    detail = exc.detail if exc.status_code != 404 else "We couldn't find the page you were looking for."
    if exc.status_code == 405:
        detail = "That page can't be opened this way."
    return render(request, "error.html", {
        "status_code": exc.status_code, "heading": headings.get(exc.status_code, "Something went wrong"),
        "detail": detail,
    }, exc.status_code)

@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    return render(request, "error.html", {
        "status_code": 422, "heading": "Invalid input",
        "detail": "Some of the information you sent wasn't valid. Please go back and check the form.",
    }, 422)

for router in (public.router, auth.router, candidate.router, employer.router):
    app.include_router(router)
