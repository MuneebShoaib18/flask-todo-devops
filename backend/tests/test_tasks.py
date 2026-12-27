import pytest


def test_tasks_need_login(client):
    assert client.get("/api/tasks").status_code == 401
    assert client.post("/api/tasks", json={"title": "x"}).status_code == 401


def test_add_and_list_tasks(user):
    assert user.post("/api/tasks", json={"title": "  Buy milk "}).status_code == 201
    user.post("/api/tasks", json={"title": "Write report"})
    titles = [task["title"] for task in user.get("/api/tasks").get_json()]
    assert titles == ["Write report", "Buy milk"]


@pytest.mark.parametrize("title", ["", "   ", "x" * 201, 5, None])
def test_add_rejects_bad_titles(user, title):
    assert user.post("/api/tasks", json={"title": title}).status_code == 400


def test_complete_a_task(user):
    task = user.post("/api/tasks", json={"title": "Study"}).get_json()
    url = f"/api/tasks/{task['id']}"
    assert user.patch(url, json={"done": True}).get_json()["done"] is True
    assert user.patch(url, json={"done": "yes"}).status_code == 400


def test_delete_a_task(user):
    task = user.post("/api/tasks", json={"title": "Study"}).get_json()
    url = f"/api/tasks/{task['id']}"
    assert user.delete(url).status_code == 204
    assert user.delete(url).status_code == 404
    assert user.get("/api/tasks").get_json() == []


def test_users_cannot_touch_each_others_tasks(user, app):
    task = user.post("/api/tasks", json={"title": "Private"}).get_json()
    url = f"/api/tasks/{task['id']}"

    other = app.test_client()
    other.post("/api/register", json={"username": "other", "password": "password123"})
    assert other.get("/api/tasks").get_json() == []
    assert other.patch(url, json={"done": True}).status_code == 404
    assert other.delete(url).status_code == 404
