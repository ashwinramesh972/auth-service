from flask import current_app
from marshmallow import Schema, ValidationError, fields, pre_load, validate


def strong_enough(password):
    min_len = current_app.config["PASSWORD_MIN_LENGTH"]
    if len(password) < min_len:
        raise ValidationError(f"Password must be at least {min_len} characters.")
    if len(password) > 128:
        raise ValidationError("Password is too long.")
    if password.isdigit() or password.isalpha():
        raise ValidationError("Use a mix of letters and numbers or symbols.")


class NormaliseEmailMixin:
    @pre_load
    def normalise_email(self, data, **kwargs):
        if isinstance(data, dict) and isinstance(data.get("email"), str):
            data = {**data, "email": data["email"].strip().lower()}
        return data


class RegisterSchema(NormaliseEmailMixin, Schema):
    email = fields.Email(required=True)
    password = fields.String(required=True, validate=strong_enough, load_only=True)
    full_name = fields.String(required=True, validate=validate.Length(min=1, max=150))
    role = fields.String(load_default=None)


class LoginSchema(NormaliseEmailMixin, Schema):
    email = fields.Email(required=True)
    password = fields.String(required=True, load_only=True)


class ChangePasswordSchema(Schema):
    current_password = fields.String(required=True, load_only=True)
    new_password = fields.String(required=True, validate=strong_enough, load_only=True)


register_schema = RegisterSchema()
login_schema = LoginSchema()
change_password_schema = ChangePasswordSchema()
