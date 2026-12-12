from sqlalchemy import func

from app.extensions import db
from app.modules.appeals.models import Appeal, AppealStatus


class AppealRepository:
    def add(self, **fields):
        appeal = Appeal(**fields)
        db.session.add(appeal)
        db.session.flush()
        return appeal

    def get(self, appeal_id):
        return db.session.get(Appeal, appeal_id)

    def get_for_update(self, appeal_id):
        return db.session.query(Appeal).filter(Appeal.id == appeal_id).with_for_update().first()

    def latest_for_user(self, user_id):
        return (db.session.query(Appeal).filter(Appeal.user_id == user_id)
                .order_by(Appeal.created_at.desc()).first())

    def list(self, status, page, per_page):
        query = db.session.query(Appeal)
        if status:
            query = query.filter(Appeal.status == status)
        # oldest open appeal first; otherwise newest first
        newest = Appeal.created_at.desc()
        order = Appeal.created_at.asc() if status == AppealStatus.OPEN else newest
        return query.order_by(order).paginate(page=page, per_page=per_page, error_out=False)

    def count_open(self):
        return (db.session.query(func.count(Appeal.id))
                .filter(Appeal.status == AppealStatus.OPEN).scalar())


appeal_repository = AppealRepository()
