from app.extensions import db
from app.modules.auth.models import RefreshToken
from app.shared.models import utcnow


class RefreshTokenRepository:
    def create(self, **fields):
        token = RefreshToken(**fields)
        db.session.add(token)
        db.session.flush()
        return token

    def get_by_hash(self, token_hash):
        return db.session.query(RefreshToken).filter_by(token_hash=token_hash).first()

    def revoke_family(self, family_id):
        (db.session.query(RefreshToken)
         .filter(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
         .update({"revoked_at": utcnow()}, synchronize_session=False))

    def revoke_all_for_user(self, user_id):
        (db.session.query(RefreshToken)
         .filter(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
         .update({"revoked_at": utcnow()}, synchronize_session=False))


refresh_token_repository = RefreshTokenRepository()
