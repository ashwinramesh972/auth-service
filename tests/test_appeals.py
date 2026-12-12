from datetime import timedelta

from app.extensions import db
from app.modules.appeals.models import Appeal
from app.modules.users.models import User
from app.shared.models import utcnow
from tests.conftest import PASSWORD, auth_header

CREDS = {"email": "user@example.com", "password": PASSWORD}
MESSAGE = "I think this was a mistake — my events were cancelled because the venue flooded."


def ban(user, reason="Cancelled too many events"):
    user.banned_at = utcnow()
    user.ban_reason = reason
    db.session.commit()


def appeal(client, email="user@example.com", password=PASSWORD, message=MESSAGE):
    return client.post("/appeals", json={"email": email, "password": password, "message": message})


def admin_token(make_user, login):
    make_user(email="admin@example.com", roles=["admin"], name="Admin")
    return login("admin@example.com")


def test_banned_user_can_appeal_without_logging_in(client, make_user):
    ban(make_user())
    assert client.post("/login", json=CREDS).status_code == 403
    res = appeal(client)
    assert res.status_code == 201 and res.json["data"]["status"] == "open"
    assert Appeal.query.one().ban_reason == "Cancelled too many events"


def test_appeal_needs_the_right_password_and_a_ban(client, make_user):
    make_user()
    assert appeal(client, password="wrong").status_code == 401
    assert appeal(client, email="nobody@example.com").status_code == 401
    res = appeal(client)  # not banned
    assert res.status_code == 409 and "isn't banned" in res.json["message"]


def test_message_length(client, make_user):
    ban(make_user())
    assert appeal(client, message="pls unban").status_code == 422


def test_one_open_appeal_at_a_time_and_a_week_after_rejection(client, make_user, login):
    ban(make_user())
    appeal(client)
    assert appeal(client).status_code == 409

    token = admin_token(make_user, login)
    appeal_id = Appeal.query.one().id
    client.post(f"/appeals/{appeal_id}/reject", json={"note": "Three cancellations in a month"},
                headers=auth_header(token))
    res = appeal(client)
    assert res.status_code == 429 and "appeal again from" in res.json["message"]

    a = db.session.get(Appeal, appeal_id)
    a.decided_at = utcnow() - timedelta(days=8)
    db.session.commit()
    assert appeal(client).status_code == 201


def test_status_check(client, make_user):
    ban(make_user())
    empty = client.post("/appeals/status", json=CREDS).json["data"]
    assert empty == {"ban_reason": "Cancelled too many events", "appeal": None}
    appeal(client)
    data = client.post("/appeals/status", json=CREDS).json["data"]
    assert data["appeal"]["status"] == "open"


def test_admin_accepts_and_the_user_can_log_in(client, make_user, login):
    user = make_user()
    ban(user)
    appeal(client)
    token = admin_token(make_user, login)

    inbox = client.get("/appeals", headers=auth_header(token)).json["data"]
    assert inbox["open"] == 1
    item = inbox["appeals"][0]
    assert (item["user_email"], item["ban_reason"], item["still_banned"]) == (
        "user@example.com", "Cancelled too many events", True)

    res = client.post(f"/appeals/{item['id']}/accept", json={"note": "Venue issue, fair enough"},
                      headers=auth_header(token))
    assert res.status_code == 200 and res.json["data"]["status"] == "accepted"
    assert not db.session.get(User, user.id).is_banned
    assert client.post("/login", json=CREDS).status_code == 200
    again = client.post(f"/appeals/{item['id']}/reject", headers=auth_header(token))
    assert again.status_code == 409
    assert client.get("/appeals", headers=auth_header(token)).json["data"]["open"] == 0


def test_rejecting_keeps_the_ban(client, make_user, login):
    user = make_user()
    ban(user)
    appeal(client)
    token = admin_token(make_user, login)
    appeal_id = Appeal.query.one().id
    client.post(f"/appeals/{appeal_id}/reject", headers=auth_header(token))
    assert db.session.get(User, user.id).is_banned
    resolved = client.get("/appeals?status=rejected", headers=auth_header(token)).json["data"]
    assert len(resolved["appeals"]) == 1


def test_inbox_is_admin_only(client, make_user, login):
    make_user()
    assert client.get("/appeals", headers=auth_header(login())).status_code == 403
    assert client.get("/appeals").status_code == 401
