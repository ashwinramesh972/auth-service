from flask import g, request

from app.modules.appeals.schemas import (
    AdminAppealSchema,
    CredentialsSchema,
    DecideSchema,
    ListSchema,
    MyAppealSchema,
    SubmitSchema,
)
from app.modules.appeals.service import appeal_service
from app.shared.response import api_response
from app.shared.validation import load


class AppealController:
    def __init__(self, service=appeal_service):
        self.service = service

    def submit(self):
        data = load(SubmitSchema(), request.get_json(silent=True))
        appeal = self.service.submit(data["email"], data["password"], data["message"])
        return api_response("success", "Appeal sent — we'll email you when it's reviewed",
                            MyAppealSchema().dump(appeal), 201)

    def status(self):
        data = load(CredentialsSchema(), request.get_json(silent=True))
        user, appeal = self.service.status(data["email"], data["password"])
        return api_response("success", "Appeal status", {
            "ban_reason": user.ban_reason,
            "appeal": MyAppealSchema().dump(appeal) if appeal else None,
        })

    def list(self):
        args = load(ListSchema(), request.args.to_dict())
        status = None if args["status"] == "all" else args["status"]
        page, open_count = self.service.list(status, args["page"], args["per_page"])
        return api_response("success", "Appeals", {
            "appeals": AdminAppealSchema(many=True).dump(page.items),
            "open": open_count,
            "pagination": {"page": page.page, "per_page": page.per_page,
                           "total_records": page.total, "total_pages": page.pages},
        })

    def decide(self, appeal_id, accept):
        note = load(DecideSchema(), request.get_json(silent=True))["note"]
        appeal = self.service.decide(g.user_id, appeal_id, accept, note)
        message = "Appeal accepted — the user is unbanned" if accept else "Appeal rejected"
        return api_response("success", message, AdminAppealSchema().dump(appeal))


appeal_controller = AppealController()
