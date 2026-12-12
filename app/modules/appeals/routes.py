from flask import Blueprint

from app.modules.appeals.controller import appeal_controller
from app.shared.auth import ADMIN, require_auth

appeals_bp = Blueprint("appeals", __name__)


@appeals_bp.post("")
def submit():
    """No login — banned users can't log in. Email + password prove who's appealing."""
    return appeal_controller.submit()


@appeals_bp.post("/status")
def status():
    return appeal_controller.status()


# --- admin only ---

@appeals_bp.get("")
@require_auth(ADMIN)
def list_appeals():
    return appeal_controller.list()


@appeals_bp.post("/<appeal_id>/accept")
@require_auth(ADMIN)
def accept(appeal_id):
    return appeal_controller.decide(appeal_id, accept=True)


@appeals_bp.post("/<appeal_id>/reject")
@require_auth(ADMIN)
def reject(appeal_id):
    return appeal_controller.decide(appeal_id, accept=False)
