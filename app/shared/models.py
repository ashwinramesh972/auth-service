from datetime import UTC, datetime

from app.extensions import db


def utcnow():
    return datetime.now(UTC)


def as_utc(value):
    """SQLite hands back naive datetimes; Postgres gives aware ones. Normalise before comparing."""
    if value is None or value.tzinfo is not None:
        return value
    return value.replace(tzinfo=UTC)


class TimestampMixin:
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )
