import smtplib
from email.message import EmailMessage

from flask import current_app


def send_email(to, subject, body):
    """Sends a plain-text email. With no MAIL_SERVER configured (local dev) it just logs it."""
    cfg = current_app.config
    if not cfg["MAIL_SERVER"]:
        current_app.logger.info("email (not sent, no MAIL_SERVER) to=%s subject=%s\n%s",
                                to, subject, body)
        return

    msg = EmailMessage()
    msg["From"] = cfg["MAIL_FROM"]
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP(cfg["MAIL_SERVER"], cfg["MAIL_PORT"], timeout=10) as smtp:
        if cfg["MAIL_USE_TLS"]:
            smtp.starttls()
        if cfg["MAIL_USERNAME"]:
            smtp.login(cfg["MAIL_USERNAME"], cfg["MAIL_PASSWORD"])
        smtp.send_message(msg)
