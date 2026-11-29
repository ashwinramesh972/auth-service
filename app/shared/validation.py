from marshmallow import ValidationError

from app.shared.errors import ApiError


def load(schema, data):
    """Validate a request body with a marshmallow schema, or raise a 422 with field errors."""
    try:
        return schema.load(data or {})
    except ValidationError as err:
        raise ApiError("Validation failed", 422, err.messages) from err
