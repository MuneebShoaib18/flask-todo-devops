from sqlalchemy.exc import OperationalError

from app.extensions import db


def test_health_endpoints(client):
    assert client.get("/health/live").status_code == 200
    assert client.get("/health/ready").status_code == 200
    assert client.get("/api/info").get_json()["served_by"]


def test_not_ready_when_database_is_down(client, monkeypatch):
    def broken(*_args, **_kwargs):
        raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    monkeypatch.setattr(db.session, "execute", broken)
    assert client.get("/health/ready").status_code == 503
    assert client.get("/health/live").status_code == 200


def test_metrics_count_requests_by_route(user):
    task = user.post("/api/tasks", json={"title": "Measure"}).get_json()
    user.delete(f"/api/tasks/{task['id']}")
    text = user.get("/metrics").get_data(as_text=True)
    assert 'endpoint="/api/tasks/<int:task_id>"' in text
    assert f'endpoint="/api/tasks/{task["id"]}"' not in text
    assert 'endpoint="/metrics"' not in text


def test_unknown_url_returns_json(client):
    response = client.get("/nope")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Not found"}
