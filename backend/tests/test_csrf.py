import pytest

GOOD = {"username": "saad", "password": "password123"}


@pytest.fixture
def protected(app):
    app.config["WTF_CSRF_ENABLED"] = True
    return app.test_client()


def test_changes_without_a_token_are_refused(protected):
    response = protected.post("/api/register", json=GOOD)
    assert response.status_code == 400
    assert "Reload" in response.get_json()["error"]


def test_changes_with_a_token_are_accepted(protected):
    token = protected.get("/api/csrf").get_json()["token"]
    headers = {"X-CSRFToken": token}
    assert protected.post("/api/register", json=GOOD, headers=headers).status_code == 201


def test_reading_needs_no_token(protected):
    assert protected.get("/api/info").status_code == 200
