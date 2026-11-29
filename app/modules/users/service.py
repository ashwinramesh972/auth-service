import uuid

from flask import current_app

from app.extensions import db
from app.modules.auth.repository import refresh_token_repository
from app.modules.users.repository import user_repository
from app.shared.errors import ApiError
from app.shared.models import utcnow


class UserService:
    def __init__(self, repo=user_repository, tokens=refresh_token_repository):
        self.repo = repo
        self.tokens = tokens

    def get_user(self, user_id):
        try:
            user_id = uuid.UUID(str(user_id))
        except ValueError as err:
            raise ApiError("User not found", 404) from err
        user = self.repo.get_by_id(user_id)
        if not user:
            raise ApiError("User not found", 404)
        return user

    def update_profile(self, user_id, data):
        user = self.get_user(user_id)
        user.full_name = data["full_name"].strip()
        db.session.commit()
        return user

    def list_users(self, **params):
        return self.repo.paginate(**params)

    def set_roles(self, user_id, roles, acting_user_id):
        allowed = current_app.config["ALLOWED_ROLES"]
        unknown = [r for r in roles if r not in allowed]
        if unknown:
            raise ApiError(f"Unknown role(s): {', '.join(unknown)}", 422,
                           {"allowed_roles": allowed})

        user = self.get_user(user_id)
        admin_role = current_app.config["ADMIN_ROLE"]
        if str(user.id) == str(acting_user_id) and admin_role not in roles:
            raise ApiError("You can't remove your own admin role", 409)

        user.roles = sorted(set(roles))
        db.session.commit()
        return user

    def ban(self, user_id, reason, acting_user_id):
        user = self.get_user(user_id)
        if str(user.id) == str(acting_user_id):
            raise ApiError("You can't ban yourself", 409)
        if user.is_banned:
            raise ApiError("User is already banned", 409)

        user.banned_at = utcnow()
        user.ban_reason = reason
        # kick them out everywhere: no new access tokens can be minted
        self.tokens.revoke_all_for_user(user.id)
        db.session.commit()
        return user

    def unban(self, user_id):
        user = self.get_user(user_id)
        if not user.is_banned:
            raise ApiError("User is not banned", 409)
        user.banned_at = None
        user.ban_reason = None
        db.session.commit()
        return user


user_service = UserService()
