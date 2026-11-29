from flask import request

from app.modules.password_reset.schemas import forgot_password_schema, reset_password_schema
from app.modules.password_reset.service import password_reset_service
from app.shared.response import api_response
from app.shared.validation import load


class PasswordResetController:
    def __init__(self, service=password_reset_service):
        self.service = service

    def forgot(self):
        data = load(forgot_password_schema, request.get_json(silent=True))
        self.service.request_reset(data["email"])
        return api_response("success",
                            "If that email is registered, a reset link has been sent")

    def reset(self):
        data = load(reset_password_schema, request.get_json(silent=True))
        self.service.reset_password(data["token"], data["password"])
        return api_response("success", "Password updated, please log in")


password_reset_controller = PasswordResetController()
