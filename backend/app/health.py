"""Health endpoints for Docker, Kubernetes and the load-balancing demo."""
import socket

from flask import Blueprint, current_app, jsonify
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .extensions import db

health_bp = Blueprint("health", __name__)


@health_bp.get("/health/live")
def live():
    """Is the process running? If this fails, Kubernetes restarts the pod."""
    return jsonify(status="alive")


@health_bp.get("/health/ready")
def ready():
    """Can we serve users? If this fails, the pod stops receiving traffic."""
    try:
        db.session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        current_app.logger.warning("Readiness check failed: database unreachable")
        return jsonify(status="database unreachable"), 503
    return jsonify(status="ready")


@health_bp.get("/api/info")
def info():
    """The container or pod name, so scaling is visible in the web page."""
    return jsonify(served_by=socket.gethostname())
