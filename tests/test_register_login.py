from tests.conftest import PASSWORD, auth_header


def register(client, **overrides):
    body = {"email": "new@example.com", "password": PASSWORD, "full_name": "New Person"}
    body.update(overrides)
    return client.post("/register", json=body)


def test_register_creates_user_with_default_role_and_sets_cookie(client):
    res = register(client)
    assert res.status_code == 201
    data = res.json["data"]
    assert data["user"]["email"] == "new@example.com"
    assert data["user"]["roles"] == ["user"]
    assert "password_hash" not in data["user"]
    assert data["token_type"] == "Bearer"

    cookie = res.headers["Set-Cookie"]
    assert "refresh_token=" in cookie and "HttpOnly" in cookie


def test_register_with_allowed_signup_role(client):
    res = register(client, role="organizer")
    assert res.json["data"]["user"]["roles"] == ["organizer"]


def test_cannot_sign_up_as_admin(client):
    res = register(client, role="admin")
    assert res.status_code == 422


def test_register_normalises_email_and_rejects_duplicates(client):
    register(client, email="Someone@Example.com ")
    res = register(client, email="someone@example.com")
    assert res.status_code == 409


def test_register_validates_input(client):
    res = client.post("/register", json={"email": "not-an-email", "password": "123"})
    assert res.status_code == 422
    errors = res.json["data"]
    assert {"email", "password", "full_name"} <= errors.keys()


def test_weak_password_rejected(client):
    res = register(client, password="12345678")
    assert res.status_code == 422
    assert "password" in res.json["data"]


def test_login_success(client, make_user):
    make_user()
    res = client.post("/login", json={"email": "USER@example.com", "password": PASSWORD})
    assert res.status_code == 200
    assert res.json["data"]["access_token"]
    assert res.json["data"]["user"]["last_login_at"] is not None


def test_login_wrong_password_and_unknown_email_look_the_same(client, make_user):
    make_user()
    wrong = client.post("/login", json={"email": "user@example.com", "password": "nope1234"})
    unknown = client.post("/login", json={"email": "ghost@example.com", "password": "nope1234"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json["message"] == unknown.json["message"]


def test_access_token_works_on_protected_route(client, make_user, login):
    make_user()
    token = login()
    res = client.get("/users/me", headers=auth_header(token))
    assert res.status_code == 200
    assert res.json["data"]["email"] == "user@example.com"


def test_protected_route_without_token(client):
    assert client.get("/users/me").status_code == 401


def test_garbage_token_rejected(client):
    res = client.get("/users/me", headers=auth_header("abc.def.ghi"))
    assert res.status_code == 401
