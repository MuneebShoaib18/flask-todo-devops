"""Create, list, update and delete tasks. Users only ever see their own."""
from flask import Blueprint, g, jsonify, request

from .auth import login_required
from .extensions import db
from .models import Task

tasks_bp = Blueprint("tasks", __name__)

MAX_TITLE_LENGTH = 200


def json_body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def find_own_task(task_id):
    return db.session.execute(
        db.select(Task).filter_by(id=task_id, user_id=g.user.id)
    ).scalar_one_or_none()


@tasks_bp.get("/tasks")
@login_required
def list_tasks():
    tasks = db.session.execute(
        db.select(Task).filter_by(user_id=g.user.id).order_by(Task.id.desc())
    ).scalars()
    return jsonify([task.to_dict() for task in tasks])


@tasks_bp.post("/tasks")
@login_required
def add_task():
    title = json_body().get("title")
    title = title.strip() if isinstance(title, str) else ""
    if not title or len(title) > MAX_TITLE_LENGTH:
        return jsonify(error="Task must be 1-200 characters"), 400
    task = Task(title=title, user_id=g.user.id)
    db.session.add(task)
    db.session.commit()
    return jsonify(task.to_dict()), 201


@tasks_bp.patch("/tasks/<int:task_id>")
@login_required
def update_task(task_id):
    done = json_body().get("done")
    if not isinstance(done, bool):
        return jsonify(error="'done' must be true or false"), 400
    task = find_own_task(task_id)
    if task is None:
        return jsonify(error="Task not found"), 404
    task.done = done
    db.session.commit()
    return jsonify(task.to_dict())


@tasks_bp.delete("/tasks/<int:task_id>")
@login_required
def delete_task(task_id):
    task = find_own_task(task_id)
    if task is None:
        return jsonify(error="Task not found"), 404
    db.session.delete(task)
    db.session.commit()
    return "", 204
