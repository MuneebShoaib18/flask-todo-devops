"""Application factory for the To-Do API (the backend tier)."""
import os

from flask import Flask, jsonify
from flask_wtf.csrf import CSRFError, CSRFProtect
from sqlalchemy.engine import URL

from .auth import auth_bp
from .extensions import db
from .health import health_bp
from .metrics import register_metrics
from .tasks import tasks_bp


def database_url():
    """Build the PostgreSQL URL from the DB_* environment variables."""
    return URL.create(
        "postgresql+psycopg",
        username=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        host=os.environ.get("DB_HOST", "db"),
        port=int(os.environ.get("DB_PORT", "5432")),
        database=os.environ["DB_NAME"],
    )


def create_app(config=None):
    app = Flask(__name__)
    # Every change must carry a token that only our own page can read. Without
    # it, another website could send requests with a logged-in user's cookie.
    csrf = CSRFProtect()
    csrf.init_app(app)
    if config is None:
        config = {
            # Signs the session cookie. Every replica must share the same key,
            # otherwise a login made on one pod is rejected by the next one.
            "SECRET_KEY": os.environ["SECRET_KEY"],
            "SQLALCHEMY_DATABASE_URI": database_url(),
            "SQLALCHEMY_ENGINE_OPTIONS": {
                "pool_pre_ping": True,
                "connect_args": {"connect_timeout": 3},
            },
        }
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        MAX_CONTENT_LENGTH=16 * 1024,
    )
    app.config.update(config)

    db.init_app(app)
    register_metrics(app)
    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp, url_prefix="/api")
    app.register_blueprint(tasks_bp, url_prefix="/api")

    app.register_error_handler(
        CSRFError, json_error(400, "The page is out of date. Reload it and try again")
    )
    for code, message in (
        (404, "Not found"),
        (405, "Method not allowed"),
        (413, "Request is too large"),
        (500, "Something went wrong on the server"),
    ):
        app.register_error_handler(code, json_error(code, message))
    return app


def json_error(code, message):
    def handler(_error):
        return jsonify(error=message), code

    return handler
