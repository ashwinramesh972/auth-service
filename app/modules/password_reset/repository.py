from app.extensions import db
from app.modules.password_reset.models import PasswordResetToken
from app.shared.models import utcnow


class PasswordResetRepository:
    def create(self, **fields):
        token = PasswordResetToken(**fields)
        db.session.add(token)
        db.session.flush()
        return token

    def get_by_hash(self, token_hash):
        return db.session.query(PasswordResetToken).filter_by(token_hash=token_hash).first()

    def invalidate_for_user(self, user_id):
        """Only the newest reset link should work."""
        (db.session.query(PasswordResetToken)
         .filter(PasswordResetToken.user_id == user_id, PasswordResetToken.used_at.is_(None))
         .update({"used_at": utcnow()}, synchronize_session=False))


password_reset_repository = PasswordResetRepository()
