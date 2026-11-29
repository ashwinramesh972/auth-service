import re
from datetime import timedelta

import pytest

from app.extensions import db
from app.modules.password_reset.models import PasswordResetToken
from app.modules.password_reset.service import password_reset_service
from app.shared.models import utcnow


@pytest.fixture
def outbox(monkeypatch):
    sent = []
    monkeypatch.setattr(password_reset_service, "mailer",
                        lambda to, subject, body: sent.append((to, subject, body)))
    return sent


def token_from(email_body):
    return re.search(r"token=([\w-]+)", email_body).group(1)


def test_forgot_sends_link_for_known_email(client, make_user, outbox):
    make_user()
    res = client.post("/password/forgot", json={"email": "user@example.com"})
    assert res.status_code == 200
    assert len(outbox) == 1 and outbox[0][0] == "user@example.com"


def test_forgot_gives_same_answer_for_unknown_email(client, outbox):
    res = client.post("/password/forgot", json={"email": "ghost@example.com"})
    assert res.status_code == 200
    assert outbox == []


def test_reset_sets_new_password_and_link_is_single_use(client, make_user, outbox):
    make_user()
    client.post("/password/forgot", json={"email": "user@example.com"})
    token = token_from(outbox[0][2])

    res = client.post("/password/reset", json={"token": token, "password": "fresh-pass-9"})
    assert res.status_code == 200
    assert client.post("/login", json={"email": "user@example.com",
                                       "password": "fresh-pass-9"}).status_code == 200

    again = client.post("/password/reset", json={"token": token, "password": "another-1"})
    assert again.status_code == 400


def test_only_newest_link_works(client, make_user, outbox):
    make_user()
    client.post("/password/forgot", json={"email": "user@example.com"})
    client.post("/password/forgot", json={"email": "user@example.com"})
    old, new = token_from(outbox[0][2]), token_from(outbox[1][2])

    assert client.post("/password/reset",
                       json={"token": old, "password": "fresh-pass-9"}).status_code == 400
    assert client.post("/password/reset",
                       json={"token": new, "password": "fresh-pass-9"}).status_code == 200


def test_expired_link_rejected(client, make_user, outbox):
    make_user()
    client.post("/password/forgot", json={"email": "user@example.com"})
    db.session.query(PasswordResetToken).update(
        {"expires_at": utcnow() - timedelta(minutes=1)})
    db.session.commit()

    token = token_from(outbox[0][2])
    res = client.post("/password/reset", json={"token": token, "password": "fresh-pass-9"})
    assert res.status_code == 400
