from functools import wraps

from flask import current_app, g, request

from app.shared.errors import ApiError

# Placeholder for "whatever ADMIN_ROLE is configured as" — the config isn't
# available yet when decorators run at import time.
ADMIN = "__admin__"


def bearer_token():
    header = request.headers.get("Authorization", "")
    if header.startswith("Bearer "):
        return header[7:].strip() or None
    return None


def require_auth(*roles):
    """Protects a route. With roles given, the user needs at least one of them.

    Sets g.claims (the decoded token) and g.user_id.
    """

    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            from app.modules.auth.tokens import is_access_token_revoked, token_manager

            token = bearer_token()
            if not token:
                raise ApiError("Missing access token", 401)

            claims = token_manager.decode_access_token(token)
            if is_access_token_revoked(claims["jti"]):
                raise ApiError("Token has been revoked", 401)
            wanted = {current_app.config["ADMIN_ROLE"] if r == ADMIN else r for r in roles}
            if wanted and not wanted & set(claims.get("roles", [])):
                raise ApiError("You don't have permission to do this", 403)

            g.claims = claims
            g.user_id = claims["sub"]
            return view(*args, **kwargs)

        return wrapper

    return decorator


def optional_claims():
    """Claims of a valid, non-revoked bearer token if one was sent, else None.
    For endpoints like logout that work with or without a token."""
    from app.modules.auth.tokens import is_access_token_revoked, token_manager

    token = bearer_token()
    if not token:
        return None
    try:
        claims = token_manager.decode_access_token(token)
    except ApiError:
        return None
    return None if is_access_token_revoked(claims["jti"]) else claims
