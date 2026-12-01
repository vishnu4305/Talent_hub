import logging
import smtplib
from email.message import EmailMessage
import config
logger = logging.getLogger("talenthub")

def send_email(to: str, subject: str, body: str) -> None:
    """Send an email via SMTP. Without SMTP settings (local dev) it is logged instead."""
    if not config.SMTP_HOST:
        logger.warning("SMTP not configured - email NOT sent.\nTo: %s\nSubject: %s\n\n%s", to, subject, body)
        return
    msg = EmailMessage()
    msg["From"] = config.SMTP_FROM
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    try:
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=10) as smtp:
            smtp.starttls()
            if config.SMTP_USER:
                smtp.login(config.SMTP_USER, config.SMTP_PASSWORD)
            smtp.send_message(msg)
    except Exception:
        logger.exception("Could not send email to %s", to)
