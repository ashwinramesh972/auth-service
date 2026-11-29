from flask import Blueprint, request

from app.modules.auth.controller import auth_controller, clear_refresh_cookie
from app.shared.auth import require_auth

auth_bp = Blueprint("auth", __name__)


@auth_bp.after_request
def drop_dead_refresh_cookie(response):
    # if a refresh fails the browser's cookie is useless — remove it
    if request.endpoint == "auth.refresh" and response.status_code in (401, 403):
        clear_refresh_cookie(response)
    return response


@auth_bp.post("/register")
def register():
    return auth_controller.register()


@auth_bp.post("/login")
def login():
    return auth_controller.login()


@auth_bp.post("/refresh")
def refresh():
    return auth_controller.refresh()


@auth_bp.post("/logout")
def logout():
    return auth_controller.logout()


@auth_bp.post("/logout-all")
@require_auth()
def logout_everywhere():
    return auth_controller.logout_everywhere()


@auth_bp.post("/change-password")
@require_auth()
def change_password():
    return auth_controller.change_password()


@auth_bp.get("/.well-known/jwks.json")
def jwks():
    return auth_controller.jwks()
