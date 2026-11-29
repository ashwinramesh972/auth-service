from flask import Blueprint

from app.modules.password_reset.controller import password_reset_controller

password_reset_bp = Blueprint("password_reset", __name__)


@password_reset_bp.post("/forgot")
def forgot():
    return password_reset_controller.forgot()


@password_reset_bp.post("/reset")
def reset():
    return password_reset_controller.reset()
