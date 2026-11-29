from tests.conftest import auth_header


def test_update_my_profile(client, make_user, login):
    make_user()
    token = login()
    res = client.patch("/users/me", headers=auth_header(token), json={"full_name": "Renamed"})
    assert res.status_code == 200
    assert res.json["data"]["full_name"] == "Renamed"


def test_non_admin_cannot_list_users(client, make_user, login):
    make_user()
    token = login()
    assert client.get("/users", headers=auth_header(token)).status_code == 403


def test_admin_lists_and_searches_users(client, make_user, login):
    make_user("admin@example.com", roles=["admin"], name="Admin")
    make_user("alice@example.com", name="Alice")
    make_user("bob@example.com", name="Bob")
    token = login("admin@example.com")

    res = client.get("/users?search=ali", headers=auth_header(token))
    assert res.status_code == 200
    assert [u["email"] for u in res.json["data"]["users"]] == ["alice@example.com"]
    assert res.json["data"]["pagination"]["total_records"] == 1


def test_admin_sets_roles(client, make_user, login):
    make_user("admin@example.com", roles=["admin"])
    user = make_user("alice@example.com")
    token = login("admin@example.com")

    res = client.put(f"/users/{user.id}/roles", headers=auth_header(token),
                     json={"roles": ["organizer", "user"]})
    assert res.status_code == 200
    assert res.json["data"]["roles"] == ["organizer", "user"]

    bad = client.put(f"/users/{user.id}/roles", headers=auth_header(token),
                     json={"roles": ["wizard"]})
    assert bad.status_code == 422


def test_admin_cannot_remove_own_admin_role(client, make_user, login):
    admin = make_user("admin@example.com", roles=["admin"])
    token = login("admin@example.com")
    res = client.put(f"/users/{admin.id}/roles", headers=auth_header(token),
                     json={"roles": ["user"]})
    assert res.status_code == 409


def test_ban_blocks_login_and_refresh_then_unban(app, client, make_user, login):
    make_user("admin@example.com", roles=["admin"])
    user = make_user("alice@example.com")
    admin_token = login("admin@example.com")

    alice = app.test_client()
    alice.post("/login", json={"email": "alice@example.com", "password": "s3cret-pass"})

    res = client.post(f"/users/{user.id}/ban", headers=auth_header(admin_token),
                      json={"reason": "spam"})
    assert res.status_code == 200
    assert res.json["data"]["is_banned"] is True

    assert alice.post("/refresh").status_code in (401, 403)
    blocked = alice.post("/login", json={"email": "alice@example.com", "password": "s3cret-pass"})
    assert blocked.status_code == 403
    assert blocked.json["data"]["reason"] == "spam"

    client.post(f"/users/{user.id}/unban", headers=auth_header(admin_token))
    ok = alice.post("/login", json={"email": "alice@example.com", "password": "s3cret-pass"})
    assert ok.status_code == 200


def test_admin_cannot_ban_self(client, make_user, login):
    admin = make_user("admin@example.com", roles=["admin"])
    token = login("admin@example.com")
    assert client.post(f"/users/{admin.id}/ban", headers=auth_header(token)).status_code == 409


def test_unknown_user_id_is_404(client, make_user, login):
    make_user("admin@example.com", roles=["admin"])
    token = login("admin@example.com")
    assert client.get("/users/not-a-uuid", headers=auth_header(token)).status_code == 404
