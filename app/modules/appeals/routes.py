from flask import Blueprint, g, request
from marshmallow import EXCLUDE, Schema, fields, validate

from app.modules.appeals.models import AppealStatus
from app.modules.appeals.service import appeal_service
from app.shared.auth import ADMIN, require_auth
from app.shared.response import api_response
from app.shared.validation import load

appeals_bp = Blueprint("appeals", __name__)


class CredentialsSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    email = fields.Email(required=True)
    password = fields.String(required=True, validate=validate.Length(min=1, max=200))


class SubmitSchema(CredentialsSchema):
    message = fields.String(required=True, validate=validate.Length(min=20, max=2000,
                            error="Explain in at least 20 characters (up to 2000)."))


class DecideSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    note = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=1000))


class ListSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    status = fields.String(load_default=AppealStatus.OPEN,
                           validate=validate.OneOf((*AppealStatus.ALL, "all")))
    page = fields.Integer(load_default=1, validate=validate.Range(min=1))
    per_page = fields.Integer(load_default=20, validate=validate.Range(min=1, max=100))


class MyAppealSchema(Schema):
    id = fields.UUID()
    status = fields.String()
    message = fields.String()
    admin_note = fields.String(allow_none=True)
    created_at = fields.DateTime()
    decided_at = fields.DateTime(allow_none=True)


class AdminAppealSchema(MyAppealSchema):
    user_id = fields.UUID()
    user_email = fields.Function(lambda a: a.user.email)
    user_name = fields.Function(lambda a: a.user.full_name)
    ban_reason = fields.String(allow_none=True)
    still_banned = fields.Function(lambda a: a.user.is_banned)


@appeals_bp.post("")
def submit():
    """No login — banned users can't log in. Email + password prove who's appealing."""
    data = load(SubmitSchema(), request.get_json(silent=True))
    appeal = appeal_service.submit(data["email"], data["password"], data["message"])
    return api_response("success", "Appeal sent — we'll email you when it's reviewed",
                        MyAppealSchema().dump(appeal), 201)


@appeals_bp.post("/status")
def status():
    data = load(CredentialsSchema(), request.get_json(silent=True))
    user, appeal = appeal_service.status(data["email"], data["password"])
    return api_response("success", "Appeal status", {
        "ban_reason": user.ban_reason, "appeal": MyAppealSchema().dump(appeal) if appeal else None})


@appeals_bp.get("")
@require_auth(ADMIN)
def list_appeals():
    args = load(ListSchema(), request.args.to_dict())
    page, open_count = appeal_service.list(None if args["status"] == "all" else args["status"],
                                           args["page"], args["per_page"])
    return api_response("success", "Appeals", {
        "appeals": AdminAppealSchema(many=True).dump(page.items),
        "open": open_count,
        "pagination": {"page": page.page, "per_page": page.per_page, "total_records": page.total,
                       "total_pages": page.pages},
    })


@appeals_bp.post("/<appeal_id>/accept")
@require_auth(ADMIN)
def accept(appeal_id):
    note = load(DecideSchema(), request.get_json(silent=True))["note"]
    appeal = appeal_service.decide(g.user_id, appeal_id, True, note)
    return api_response("success", "Appeal accepted — the user is unbanned",
                        AdminAppealSchema().dump(appeal))


@appeals_bp.post("/<appeal_id>/reject")
@require_auth(ADMIN)
def reject(appeal_id):
    note = load(DecideSchema(), request.get_json(silent=True))["note"]
    appeal = appeal_service.decide(g.user_id, appeal_id, False, note)
    return api_response("success", "Appeal rejected", AdminAppealSchema().dump(appeal))
