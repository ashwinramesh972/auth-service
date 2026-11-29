import jwt
from jwt import PyJWK

from tests.conftest import auth_header


def test_jwks_public_key_verifies_access_token(client, make_user, login, app):
    """What another service does: fetch the JWKS and verify a token with it."""
    make_user()
    token = login()

    jwks = client.get("/.well-known/jwks.json").json
    key = jwks["keys"][0]
    assert key["kty"] == "RSA" and key["alg"] == "RS256" and "d" not in key  # no private part

    header = jwt.get_unverified_header(token)
    assert header["kid"] == key["kid"]

    claims = jwt.decode(token, PyJWK(key).key, algorithms=["RS256"],
                        audience=app.config["JWT_AUDIENCE"], issuer=app.config["JWT_ISSUER"])
    assert claims["email"] == "user@example.com"
    assert claims["roles"] == ["user"]
    assert isinstance(claims["joined_at"], int)


def test_refresh_rotates_the_token(client, make_user, login):
    make_user()
    login()
    first = client.get_cookie("refresh_token").value

    res = client.post("/refresh")
    assert res.status_code == 200
    assert res.json["data"]["access_token"]
    second = client.get_cookie("refresh_token").value
    assert second != first


def test_reusing_an_old_refresh_token_kills_the_whole_session(client, make_user, login):
    make_user()
    login()
    stolen = client.get_cookie("refresh_token").value

    client.post("/refresh")  # legit user rotates -> `stolen` is now revoked
    current = client.get_cookie("refresh_token").value

    client.set_cookie("refresh_token", stolen)
    res = client.post("/refresh")
    assert res.status_code == 401
    assert "reuse" in res.json["message"].lower()

    # the legit user's newer token was revoked too
    client.set_cookie("refresh_token", current)
    assert client.post("/refresh").status_code == 401


def test_refresh_without_cookie(client):
    res = client.post("/refresh")
    assert res.status_code == 401


def test_logout_revokes_access_and_refresh(client, make_user, login):
    make_user()
    token = login()

    res = client.post("/logout", headers=auth_header(token))
    assert res.status_code == 200

    assert client.get("/users/me", headers=auth_header(token)).status_code == 401
    assert client.post("/refresh").status_code == 401


def test_logout_all_revokes_every_session(app, make_user, login):
    make_user()
    phone, laptop = app.test_client(), app.test_client()
    phone.post("/login", json={"email": "user@example.com", "password": "s3cret-pass"})
    res = laptop.post("/login", json={"email": "user@example.com", "password": "s3cret-pass"})
    token = res.json["data"]["access_token"]

    assert laptop.post("/logout-all", headers=auth_header(token)).status_code == 200
    assert phone.post("/refresh").status_code == 401


def test_change_password_logs_out_other_sessions(client, make_user, login):
    make_user()
    token = login()
    res = client.post("/change-password", headers=auth_header(token),
                      json={"current_password": "s3cret-pass", "new_password": "brand-new-1"})
    assert res.status_code == 200
    assert client.post("/refresh").status_code == 401
    assert client.post("/login", json={"email": "user@example.com",
                                       "password": "brand-new-1"}).status_code == 200


def test_change_password_needs_current_password(client, make_user, login):
    make_user()
    token = login()
    res = client.post("/change-password", headers=auth_header(token),
                      json={"current_password": "wrong-one1", "new_password": "brand-new-1"})
    assert res.status_code == 400
