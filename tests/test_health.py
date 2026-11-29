def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json["status"] == "success"


def test_ready_checks_database(client):
    res = client.get("/health/ready")
    assert res.status_code == 200


def test_unknown_route_returns_json_envelope(client):
    res = client.get("/does-not-exist")
    assert res.status_code == 404
    assert res.json["status"] == "error"
