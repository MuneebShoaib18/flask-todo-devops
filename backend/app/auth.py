"""Register, log in, log out."""
import re
from functools import wraps

from flask import Blueprint, g, jsonify, request, session
from flask_wtf.csrf import generate_csrf
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db
from .models import User

auth_bp = Blueprint("auth", __name__)

USERNAME_PATTERN = re.compile(r"[A-Za-z0-9_]{3,30}")
MIN_PASSWORD_LENGTH = 8


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        user_id = session.get("user_id")
        user = db.session.get(User, user_id) if user_id else None
        if user is None:
            return jsonify(error="Please log in first"), 401
        g.user = user
        return view(*args, **kwargs)

    return wrapper


def read_credentials():
    """Return (username, password) from the JSON body; bad types become ''."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return "", ""
    username, password = data.get("username"), data.get("password")
    return (
        username.strip() if isinstance(username, str) else "",
        password if isinstance(password, str) else "",
    )


@auth_bp.get("/csrf")
def csrf_token():
    """The token the page sends back in the X-CSRFToken header."""
    return jsonify(token=generate_csrf())


@auth_bp.post("/register")
def register():
    username, password = read_credentials()
    if not USERNAME_PATTERN.fullmatch(username):
        return jsonify(error="Username must be 3-30 letters, numbers or _"), 400
    if len(password) < MIN_PASSWORD_LENGTH:
        return jsonify(error="Password must be at least 8 characters"), 400

    user = User(username=username, password_hash=generate_password_hash(password))
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        # The UNIQUE constraint decides, so two requests at once cannot both win.
        db.session.rollback()
        return jsonify(error="That username is already taken"), 409

    session.clear()
    session["user_id"] = user.id
    return jsonify(username=user.username), 201


@auth_bp.post("/login")
def login():
    username, password = read_credentials()
    user = db.session.execute(
        db.select(User).filter_by(username=username)
    ).scalar_one_or_none()
    if user is None or not check_password_hash(user.password_hash, password):
        # One message for both cases, so nobody can probe for valid usernames.
        return jsonify(error="Wrong username or password"), 401

    session.clear()
    session["user_id"] = user.id
    return jsonify(username=user.username)


@auth_bp.post("/logout")
def logout():
    session.clear()
    return "", 204


@auth_bp.get("/me")
@login_required
def me():
    return jsonify(username=g.user.username)
