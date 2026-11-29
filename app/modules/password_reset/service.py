from datetime import timedelta

from flask import current_app

from app.extensions import db
from app.modules.auth.repository import refresh_token_repository
from app.modules.password_reset.repository import password_reset_repository
from app.modules.users.repository import user_repository
from app.shared.errors import ApiError
from app.shared.mailer import send_email
from app.shared.models import as_utc, utcnow
from app.shared.security import hash_password, hash_token, new_opaque_token


class PasswordResetService:
    def __init__(self, resets=password_reset_repository, users=user_repository,
                 refresh_tokens=refresh_token_repository, mailer=send_email):
        self.resets = resets
        self.users = users
        self.refresh_tokens = refresh_tokens
        self.mailer = mailer

    def request_reset(self, email):
        """Always looks successful to the caller, so it can't be used to find registered emails."""
        user = self.users.get_by_email(email)
        if not user or user.is_banned:
            return

        cfg = current_app.config
        raw = new_opaque_token()
        self.resets.invalidate_for_user(user.id)
        self.resets.create(
            user_id=user.id,
            token_hash=hash_token(raw),
            expires_at=utcnow() + timedelta(minutes=cfg["RESET_TOKEN_MINUTES"]),
        )
        db.session.commit()

        link = cfg["PASSWORD_RESET_URL"].format(token=raw)
        self.mailer(
            user.email,
            "Reset your password",
            f"Hi {user.full_name},\n\n"
            f"Use this link to set a new password (valid for {cfg['RESET_TOKEN_MINUTES']} "
            f"minutes):\n{link}\n\nIf you didn't ask for this, you can ignore this email.",
        )

    def reset_password(self, raw_token, new_password):
        reset = self.resets.get_by_hash(hash_token(raw_token))
        if not reset or reset.used_at is not None or as_utc(reset.expires_at) <= utcnow():
            raise ApiError("This reset link is invalid or has expired", 400)

        user = reset.user
        user.password_hash = hash_password(new_password)
        reset.used_at = utcnow()
        self.refresh_tokens.revoke_all_for_user(user.id)
        db.session.commit()


password_reset_service = PasswordResetService()
