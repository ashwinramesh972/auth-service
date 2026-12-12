"""Ban appeals. A banned user can't log in, so they prove who they are with their email and
password when sending (or checking) an appeal. One open appeal at a time, and a week's wait
after a rejection."""

import uuid
from datetime import timedelta

from app.extensions import db
from app.modules.appeals.models import AppealStatus
from app.modules.appeals.repository import appeal_repository
from app.modules.users.repository import user_repository
from app.modules.users.service import user_service
from app.shared.errors import ApiError
from app.shared.mailer import send_email
from app.shared.models import as_utc, utcnow
from app.shared.security import verify_password

COOLDOWN_AFTER_REJECTION = timedelta(days=7)


class AppealService:
    def __init__(self, repo=appeal_repository, users=user_repository):
        self.repo = repo
        self.users = users

    def _banned_user(self, email, password):
        user = self.users.get_by_email(email)
        if not user or not verify_password(user.password_hash if user else None, password):
            raise ApiError("Incorrect email or password", 401)
        if not user.is_banned:
            raise ApiError("This account isn't banned — you can log in normally", 409)
        return user

    def submit(self, email, password, message):
        user = self._banned_user(email, password)
        latest = self.repo.latest_for_user(user.id)
        if latest and latest.status == AppealStatus.OPEN:
            raise ApiError("You already have an appeal waiting for review", 409)
        if (latest and latest.status == AppealStatus.REJECTED
                and as_utc(latest.decided_at) + COOLDOWN_AFTER_REJECTION > utcnow()):
            wait_until = as_utc(latest.decided_at) + COOLDOWN_AFTER_REJECTION
            raise ApiError("Your last appeal was turned down. You can appeal again from "
                           f"{wait_until:%d %b %Y}.", 429)
        appeal = self.repo.add(user_id=user.id, message=message.strip(), ban_reason=user.ban_reason)
        db.session.commit()
        return appeal

    def status(self, email, password):
        user = self._banned_user(email, password)
        return user, self.repo.latest_for_user(user.id)

    # --- admin ---

    def list(self, status, page, per_page):
        return self.repo.list(status, page, per_page), self.repo.count_open()

    def decide(self, admin_id, appeal_id, accept, note):
        try:
            appeal = self.repo.get_for_update(uuid.UUID(str(appeal_id)))
        except ValueError:
            appeal = None
        if not appeal:
            raise ApiError("Appeal not found", 404)
        if appeal.status != AppealStatus.OPEN:
            raise ApiError(f"This appeal was already {appeal.status}", 409)

        appeal.status = AppealStatus.ACCEPTED if accept else AppealStatus.REJECTED
        appeal.admin_note = note
        appeal.decided_by = uuid.UUID(str(admin_id))
        appeal.decided_at = utcnow()
        if accept and appeal.user.is_banned:
            user_service.unban(appeal.user_id)  # commits
        else:
            db.session.commit()

        if accept:
            send_email(appeal.user.email, "Your account is active again",
                       f"Hi {appeal.user.full_name},\n\nWe reviewed your appeal and lifted the ban."
                       " You can log in again."
                       + (f"\n\nNote from the team: {note}" if note else ""))
        else:
            send_email(appeal.user.email, "About your appeal",
                       f"Hi {appeal.user.full_name},\n\nWe reviewed your appeal and the ban "
                       "stays in place."
                       + (f"\n\nNote from the team: {note}" if note else "")
                       + "\n\nYou can send a new appeal after 7 days.")
        return appeal


appeal_service = AppealService()
