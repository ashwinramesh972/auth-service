from sqlalchemy import asc, desc, or_

from app.extensions import db
from app.modules.users.models import User


class UserRepository:
    SORT_FIELDS = {
        "created_at": User.created_at,
        "email": User.email,
        "full_name": User.full_name,
        "last_login_at": User.last_login_at,
    }

    def get_by_id(self, user_id):
        return db.session.get(User, user_id)

    def get_by_email(self, email):
        return db.session.query(User).filter(User.email == email.lower()).first()

    def email_exists(self, email):
        return self.get_by_email(email) is not None

    def create(self, **fields):
        user = User(**fields)
        db.session.add(user)
        db.session.flush()  # assigns the id; the service commits
        return user

    def paginate(self, search="", banned=None, sort="created_at", order="desc",
                 page=1, per_page=20):
        query = db.session.query(User)
        if search:
            like = f"%{search}%"
            query = query.filter(or_(User.email.ilike(like), User.full_name.ilike(like)))
        if banned is True:
            query = query.filter(User.banned_at.isnot(None))
        elif banned is False:
            query = query.filter(User.banned_at.is_(None))

        column = self.SORT_FIELDS.get(sort, User.created_at)
        query = query.order_by(desc(column) if order == "desc" else asc(column))
        return query.paginate(page=page, per_page=per_page, error_out=False)


user_repository = UserRepository()
