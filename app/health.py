from flask import Blueprint, current_app
from sqlalchemy import text

from app.extensions import db
from app.shared.response import api_response

health_bp = Blueprint("health", __name__)


@health_bp.get("/health")
def health():
    """Liveness: the process is up."""
    return api_response("success", f"{current_app.config['SERVICE_NAME']} is up")


@health_bp.get("/health/ready")
def ready():
    """Readiness: the service can reach its database."""
    try:
        db.session.execute(text("SELECT 1"))
    except Exception:
        current_app.logger.exception("database check failed")
        return api_response("error", "database unreachable", code=503)
    return api_response("success", "ready")
