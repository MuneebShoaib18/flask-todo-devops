import pytest

GOOD = {"username": "saad", "password": "password123"}


def test_register_logs_the_user_in(client):
    response = client.post("/api/register", json=GOOD)
    assert response.status_code == 201
    assert client.get("/api/me").get_json() == {"username": "saad"}


@pytest.mark.parametrize(
    "body",
    [
        {"username": "ab", "password": "password123"},
        {"username": "bad name!", "password": "password123"},
        {"username": "saad", "password": "short"},
        {"username": 123, "password": "password123"},
        {"username": "saad", "password": ["password123"]},
        {},
        ["not", "an", "object"],
    ],
)
def test_register_rejects_bad_input(client, body):
    assert client.post("/api/register", json=body).status_code == 400


def test_register_rejects_duplicate_username(client):
    client.post("/api/register", json=GOOD)
    assert client.post("/api/register", json=GOOD).status_code == 409


def test_login_and_logout(client):
    client.post("/api/register", json=GOOD)
    assert client.post("/api/logout").status_code == 204
    assert client.get("/api/me").status_code == 401
    assert client.post("/api/login", json=GOOD).status_code == 200
    assert client.get("/api/me").status_code == 200


def test_login_hides_which_part_was_wrong(client):
    client.post("/api/register", json=GOOD)
    client.post("/api/logout")
    wrong_password = client.post("/api/login", json={**GOOD, "password": "wrong-one"})
    unknown_user = client.post("/api/login", json={**GOOD, "username": "nobody"})
    assert wrong_password.status_code == unknown_user.status_code == 401
    assert wrong_password.get_json() == unknown_user.get_json()


def test_password_is_not_stored_in_plain_text(client):
    from app.extensions import db
    from app.models import User

    client.post("/api/register", json=GOOD)
    stored = db.session.execute(db.select(User)).scalar_one()
    assert GOOD["password"] not in stored.password_hash
