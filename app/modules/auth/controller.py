from flask import current_app, g, jsonify, request

from app.modules.auth.schemas import change_password_schema, login_schema, register_schema
from app.modules.auth.service import auth_service
from app.modules.auth.tokens import token_manager
from app.modules.users.schemas import user_schema
from app.shared.auth import optional_claims
from app.shared.response import api_response
from app.shared.validation import load


def client_info():
    forwarded = request.headers.get("X-Forwarded-For", "")
    ip = forwarded.split(",")[0].strip() if forwarded else request.remote_addr
    return {"ip": ip, "user_agent": request.headers.get("User-Agent")}


def set_refresh_cookie(response, tokens):
    cfg = current_app.config
    response.set_cookie(
        cfg["REFRESH_COOKIE_NAME"],
        tokens.refresh_token,
        expires=tokens.refresh_expires_at,
        httponly=True,  # JavaScript can't read it -> safe from XSS
        secure=cfg["REFRESH_COOKIE_SECURE"],
        samesite=cfg["REFRESH_COOKIE_SAMESITE"],
        path=cfg["REFRESH_COOKIE_PATH"],
    )


def clear_refresh_cookie(response):
    cfg = current_app.config
    response.delete_cookie(cfg["REFRESH_COOKIE_NAME"], path=cfg["REFRESH_COOKIE_PATH"],
                           secure=cfg["REFRESH_COOKIE_SECURE"],
                           samesite=cfg["REFRESH_COOKIE_SAMESITE"])


def token_payload(user, tokens):
    return {
        "access_token": tokens.access_token,
        "token_type": "Bearer",
        "expires_in": tokens.expires_in,
        "user": user_schema.dump(user),
    }


class AuthController:
    def __init__(self, service=auth_service):
        self.service = service

    def register(self):
        data = load(register_schema, request.get_json(silent=True))
        user, tokens = self.service.register(data, client_info())
        response, code = api_response("success", "Account created",
                                      token_payload(user, tokens), 201)
        set_refresh_cookie(response, tokens)
        return response, code

    def login(self):
        data = load(login_schema, request.get_json(silent=True))
        user, tokens = self.service.login(data["email"], data["password"], client_info())
        response, code = api_response("success", "Logged in", token_payload(user, tokens))
        set_refresh_cookie(response, tokens)
        return response, code

    def refresh(self):
        raw = request.cookies.get(current_app.config["REFRESH_COOKIE_NAME"])
        user, tokens = self.service.refresh(raw, client_info())
        response, code = api_response("success", "Token refreshed", token_payload(user, tokens))
        set_refresh_cookie(response, tokens)
        return response, code

    def logout(self):
        claims = optional_claims()
        raw = request.cookies.get(current_app.config["REFRESH_COOKIE_NAME"])
        self.service.logout(raw_refresh=raw, access_claims=claims)
        response, code = api_response("success", "Logged out")
        clear_refresh_cookie(response)
        return response, code

    def logout_everywhere(self):
        self.service.logout_everywhere(g.user_id, g.claims)
        response, code = api_response("success", "Logged out of all devices")
        clear_refresh_cookie(response)
        return response, code

    def change_password(self):
        data = load(change_password_schema, request.get_json(silent=True))
        self.service.change_password(g.user_id, data["current_password"], data["new_password"])
        return api_response("success", "Password changed, other sessions were logged out")

    def jwks(self):
        # plain JWKS document (not wrapped in the envelope) so standard JWT libraries can read it
        response = jsonify(token_manager.jwks())
        response.headers["Cache-Control"] = "public, max-age=3600"
        return response


auth_controller = AuthController()
