import fakeredis
import pytest

from app import create_app
from app.extensions import db
from app.modules.auth.tokens import generate_private_key_pem
from app.modules.users.models import User
from app.shared.security import hash_password

PASSWORD = "s3cret-pass"


@pytest.fixture(scope="session")
def private_key_pem():
    return generate_private_key_pem()


@pytest.fixture
def app(private_key_pem):
    app = create_app("testing", overrides={"JWT_PRIVATE_KEY": private_key_pem})
    app.extensions["redis"] = fakeredis.FakeRedis(decode_responses=True)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def make_user(app):
    def _make(email="user@example.com", roles=("user",), name="Test User"):
        user = User(email=email, full_name=name, roles=list(roles),
                    password_hash=hash_password(PASSWORD))
        db.session.add(user)
        db.session.commit()
        return user

    return _make


@pytest.fixture
def login(client):
    """Logs in and returns the access token (the refresh cookie stays in the client)."""

    def _login(email="user@example.com", password=PASSWORD):
        res = client.post("/login", json={"email": email, "password": password})
        assert res.status_code == 200, res.json
        return res.json["data"]["access_token"]

    return _login


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}
