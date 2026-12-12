from marshmallow import EXCLUDE, Schema, fields, validate

from app.modules.appeals.models import AppealStatus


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
