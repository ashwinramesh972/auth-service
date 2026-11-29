from marshmallow import Schema, fields, validate


class UserSchema(Schema):
    """What a user looks like in API responses. Never includes the password hash."""

    id = fields.UUID()
    email = fields.Email()
    full_name = fields.String()
    roles = fields.List(fields.String())
    is_banned = fields.Boolean()
    ban_reason = fields.String(allow_none=True)
    last_login_at = fields.DateTime(allow_none=True)
    created_at = fields.DateTime()


class UpdateProfileSchema(Schema):
    full_name = fields.String(required=True, validate=validate.Length(min=1, max=150))


class SetRolesSchema(Schema):
    roles = fields.List(fields.String(), required=True, validate=validate.Length(min=1))


class BanSchema(Schema):
    reason = fields.String(load_default=None, validate=validate.Length(max=255))


user_schema = UserSchema()
users_schema = UserSchema(many=True)
update_profile_schema = UpdateProfileSchema()
set_roles_schema = SetRolesSchema()
ban_schema = BanSchema()
