from flask import Blueprint

from app.modules.users.controller import user_controller
from app.shared.auth import ADMIN, require_auth

users_bp = Blueprint("users", __name__)


@users_bp.get("/me")
@require_auth()
def me():
    return user_controller.me()


@users_bp.patch("/me")
@require_auth()
def update_me():
    return user_controller.update_me()


# --- admin only ---

@users_bp.get("")
@require_auth(ADMIN)
def list_users():
    return user_controller.list_users()


@users_bp.get("/<user_id>")
@require_auth(ADMIN)
def get_user(user_id):
    return user_controller.get_user(user_id)


@users_bp.put("/<user_id>/roles")
@require_auth(ADMIN)
def set_roles(user_id):
    return user_controller.set_roles(user_id)


@users_bp.post("/<user_id>/ban")
@require_auth(ADMIN)
def ban(user_id):
    return user_controller.ban(user_id)


@users_bp.post("/<user_id>/unban")
@require_auth(ADMIN)
def unban(user_id):
    return user_controller.unban(user_id)
