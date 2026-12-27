import pytest

from app import create_app
from app.extensions import db


@pytest.fixture
def app():
    """A fresh app on an in-memory database, so unit tests need no PostgreSQL."""
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "unit-tests-only",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            # test_csrf.py turns this back on.
            "WTF_CSRF_ENABLED": False,
        }
    )
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def user(client):
    """A client that is already logged in."""
    client.post("/api/register", json={"username": "saad", "password": "password123"})
    return client
