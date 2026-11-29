import uuid

from app.extensions import db
from app.shared.models import utcnow


class RefreshToken(db.Model):
    """One row per refresh token issued.

    Tokens from the same login share a family_id. Every refresh revokes the old
    token and issues a new one in the same family (rotation). If a revoked token
    is ever presented again, someone stole it — the whole family is revoked.
    """

    __tablename__ = "refresh_tokens"

    id = db.Column(db.Uuid, primary_key=True, default=uuid.uuid4)
    user_id = db.Column(db.Uuid, db.ForeignKey("users.id", ondelete="CASCADE"),
                        nullable=False, index=True)
    token_hash = db.Column(db.String(64), nullable=False, unique=True, index=True)
    family_id = db.Column(db.Uuid, nullable=False, index=True)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    revoked_at = db.Column(db.DateTime(timezone=True))
    replaced_by_id = db.Column(db.Uuid)
    user_agent = db.Column(db.String(255))
    ip_address = db.Column(db.String(64))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    user = db.relationship("User", lazy="joined")
