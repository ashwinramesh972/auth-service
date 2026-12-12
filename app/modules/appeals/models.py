import uuid

from app.extensions import db
from app.shared.models import utcnow


class AppealStatus:
    OPEN = "open"
    ACCEPTED = "accepted"  # the user was unbanned
    REJECTED = "rejected"
    ALL = (OPEN, ACCEPTED, REJECTED)


class Appeal(db.Model):
    """A banned user asking to be let back in. Lives here because bans do."""

    __tablename__ = "appeals"

    id = db.Column(db.Uuid, primary_key=True, default=uuid.uuid4)
    user_id = db.Column(db.Uuid, db.ForeignKey("users.id", ondelete="CASCADE"),
                        nullable=False, index=True)
    message = db.Column(db.String(2000), nullable=False)
    ban_reason = db.Column(db.String(255))  # the reason at the time, in case it changes later
    status = db.Column(db.String(16), nullable=False, default=AppealStatus.OPEN, index=True)
    admin_note = db.Column(db.String(1000))
    decided_by = db.Column(db.Uuid)
    decided_at = db.Column(db.DateTime(timezone=True))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    user = db.relationship("User")
