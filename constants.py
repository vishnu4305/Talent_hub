"""Values shared across routers and services (single source of truth)."""
JOB_TYPES = ["Full Time", "Part Time", "Internship", "Contract"]
JOB_OPEN = "Open"
JOB_CLOSED = "Closed"

# Statuses an employer can give an application
APPLICATION_STATUSES = ["Applied", "Shortlisted", "Rejected", "Hired"]

# Statuses on a candidate's tracker board
TRACKER_STATUSES = ["Wishlist", "Applied", "Interview", "Offer", "Rejected"]

# How an employer's decision shows up on the candidate's tracker
PORTAL_TO_TRACKER = {
    "Applied": "Applied",
    "Shortlisted": "Interview",
    "Hired": "Offer",
    "Rejected": "Rejected",
}

# Field limits (match the database column sizes)
MAX_TITLE = 150
MAX_LOCATION = 100
MAX_SALARY = 20

RESET_TOKEN_TTL_MINUTES = 30
LOGIN_MAX_ATTEMPTS = 5
LOGIN_WINDOW_SECONDS = 15 * 60
