import uuid

from app.extensions import db
from app.shared.models import TimestampMixin


class User(TimestampMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Uuid, primary_key=True, default=uuid.uuid4)
    email = db.Column(db.String(255), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(150), nullable=False)
    # list of role names, e.g. ["user"] — always assign a new list, don't mutate in place
    roles = db.Column(db.JSON, nullable=False, default=list)

    banned_at = db.Column(db.DateTime(timezone=True))
    ban_reason = db.Column(db.String(255))
    last_login_at = db.Column(db.DateTime(timezone=True))

    @property
    def is_banned(self):
        return self.banned_at is not None

    def __repr__(self):
        return f"<User {self.email}>"
