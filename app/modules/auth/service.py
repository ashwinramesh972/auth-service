import uuid
from dataclasses import dataclass
from datetime import timedelta

from flask import current_app

from app.extensions import db
from app.modules.auth.repository import refresh_token_repository
from app.modules.auth.tokens import revoke_access_token, token_manager
from app.modules.users.repository import user_repository
from app.shared.errors import ApiError
from app.shared.models import as_utc, utcnow
from app.shared.security import hash_password, hash_token, new_opaque_token, verify_password


@dataclass
class IssuedTokens:
    access_token: str
    expires_in: int
    refresh_token: str
    refresh_expires_at: object
    refresh_id: object


class AuthService:
    def __init__(self, users=user_repository, refresh_tokens=refresh_token_repository):
        self.users = users
        self.refresh_tokens = refresh_tokens

    def register(self, data, client=None):
        cfg = current_app.config
        role = data.get("role") or cfg["DEFAULT_ROLE"]
        if role not in cfg["SIGNUP_ROLES"]:
            raise ApiError("You can't sign up with that role", 422,
                           {"role": [f"Choose one of: {', '.join(cfg['SIGNUP_ROLES'])}"]})
        if self.users.email_exists(data["email"]):
            raise ApiError("An account with this email already exists", 409)

        try:
            user = self.users.create(
                email=data["email"],
                password_hash=hash_password(data["password"]),
                full_name=data["full_name"].strip(),
                roles=[role],
                last_login_at=utcnow(),
            )
            tokens = self._issue(user, client)
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
        return user, tokens

    def login(self, email, password, client=None):
        user = self.users.get_by_email(email)
        # verify even when the user doesn't exist, so timing doesn't reveal it
        password_ok = verify_password(user.password_hash if user else None, password)
        if not user or not password_ok:
            raise ApiError("Incorrect email or password", 401)
        if user.is_banned:
            raise ApiError("This account has been banned", 403,
                           {"reason": user.ban_reason})

        user.last_login_at = utcnow()
        tokens = self._issue(user, client)
        db.session.commit()
        return user, tokens

    def refresh(self, raw_token, client=None):
        if not raw_token:
            raise ApiError("Missing refresh token", 401)

        stored = self.refresh_tokens.get_by_hash(hash_token(raw_token))
        if not stored:
            raise ApiError("Invalid refresh token", 401)

        if stored.revoked_at is not None:
            # A token we already rotated came back -> it was copied. Kill the whole login.
            current_app.logger.warning("refresh token reuse detected, user=%s family=%s",
                                       stored.user_id, stored.family_id)
            self.refresh_tokens.revoke_family(stored.family_id)
            db.session.commit()
            raise ApiError("Refresh token reuse detected, please log in again", 401)

        if as_utc(stored.expires_at) <= utcnow():
            raise ApiError("Refresh token has expired", 401)

        user = stored.user
        if user.is_banned:
            self.refresh_tokens.revoke_all_for_user(user.id)
            db.session.commit()
            raise ApiError("This account has been banned", 403)

        tokens = self._issue(user, client, family_id=stored.family_id)
        stored.revoked_at = utcnow()
        stored.replaced_by_id = tokens.refresh_id
        db.session.commit()
        return user, tokens

    def logout(self, raw_refresh=None, access_claims=None):
        if access_claims:
            revoke_access_token(access_claims)
        if raw_refresh:
            stored = self.refresh_tokens.get_by_hash(hash_token(raw_refresh))
            if stored:
                self.refresh_tokens.revoke_family(stored.family_id)
                db.session.commit()

    def logout_everywhere(self, user_id, access_claims):
        revoke_access_token(access_claims)
        self.refresh_tokens.revoke_all_for_user(uuid.UUID(str(user_id)))
        db.session.commit()

    def change_password(self, user_id, current_password, new_password):
        user = self.users.get_by_id(uuid.UUID(str(user_id)))
        if not user or not verify_password(user.password_hash, current_password):
            raise ApiError("Current password is incorrect", 400)
        user.password_hash = hash_password(new_password)
        # log out every other session
        self.refresh_tokens.revoke_all_for_user(user.id)
        db.session.commit()

    def _issue(self, user, client=None, family_id=None):
        client = client or {}
        access_token, expires_in = token_manager.create_access_token(user)
        raw_refresh = new_opaque_token()
        expires_at = utcnow() + timedelta(days=current_app.config["REFRESH_TOKEN_DAYS"])
        row = self.refresh_tokens.create(
            user_id=user.id,
            token_hash=hash_token(raw_refresh),
            family_id=family_id or uuid.uuid4(),
            expires_at=expires_at,
            user_agent=(client.get("user_agent") or "")[:255],
            ip_address=client.get("ip"),
        )
        return IssuedTokens(access_token, expires_in, raw_refresh, expires_at, row.id)


auth_service = AuthService()
