from marshmallow import Schema, fields

from app.modules.auth.schemas import NormaliseEmailMixin, strong_enough


class ForgotPasswordSchema(NormaliseEmailMixin, Schema):
    email = fields.Email(required=True)


class ResetPasswordSchema(Schema):
    token = fields.String(required=True)
    password = fields.String(required=True, validate=strong_enough, load_only=True)


forgot_password_schema = ForgotPasswordSchema()
reset_password_schema = ResetPasswordSchema()
