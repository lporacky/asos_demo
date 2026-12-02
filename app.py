import os
import sqlite3
from contextlib import closing
from pathlib import Path

from flask import Flask, abort, g, jsonify, request
from werkzeug.exceptions import HTTPException


def get_db():
    if "db" not in g:
        from flask import current_app

        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def serialize_task(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "completed": bool(row["completed"]),
    }


def find_task(task_id):
    row = get_db().execute(
        "SELECT id, title, completed FROM tasks WHERE id = ?",
        (task_id,),
    ).fetchone()

    if row is None:
        abort(404, description="Task not found")

    return row


def json_object():
    data = request.get_json()
    if not isinstance(data, dict):
        abort(400, description="Expected a JSON object")
    return data


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=os.environ.get("DATABASE_PATH", "data/tasks.db"),
    )

    if test_config is not None:
        app.config.update(test_config)

    database = Path(app.config["DATABASE"])
    database.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(database)) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                completed INTEGER NOT NULL DEFAULT 0
                    CHECK (completed IN (0, 1))
            )
            """
        )
        connection.commit()

    @app.teardown_appcontext
    def close_db(error=None):
        connection = g.pop("db", None)
        if connection is not None:
            connection.close()

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        response = error.get_response()
        response.data = app.json.dumps({"error": error.description})
        response.content_type = "application/json"
        return response

    @app.get("/health")
    def health():
        get_db().execute("SELECT 1").fetchone()
        # return jsonify(status="BROKEN")
        return jsonify(status="OK")

    @app.get("/tasks")
    def list_tasks():
        rows = get_db().execute(
            "SELECT id, title, completed FROM tasks ORDER BY id"
        ).fetchall()
        return jsonify([serialize_task(row) for row in rows])

    @app.post("/tasks")
    def create_task():
        data = json_object()

        if set(data) != {"title"}:
            abort(400, description="Only title is required")

        title = data["title"]
        if not isinstance(title, str) or not 1 <= len(title.strip()) <= 120:
            abort(400, description="Title must contain 1 to 120 characters")

        connection = get_db()
        cursor = connection.execute(
            "INSERT INTO tasks (title) VALUES (?)",
            (title.strip(),),
        )
        connection.commit()

        task_id = cursor.lastrowid
        return (
            jsonify(serialize_task(find_task(task_id))),
            201,
            {"Location": f"/tasks/{task_id}"},
        )

    @app.get("/tasks/<int:task_id>")
    def get_task(task_id):
        return jsonify(serialize_task(find_task(task_id)))

    @app.patch("/tasks/<int:task_id>")
    def update_task(task_id):
        find_task(task_id)
        data = json_object()

        if set(data) != {"completed"} or type(data["completed"]) is not bool:
            abort(400, description="Provide completed as a boolean")

        connection = get_db()
        connection.execute(
            "UPDATE tasks SET completed = ? WHERE id = ?",
            (int(data["completed"]), task_id),
        )
        connection.commit()

        return jsonify(serialize_task(find_task(task_id)))

    @app.delete("/tasks/<int:task_id>")
    def delete_task(task_id):
        find_task(task_id)
        connection = get_db()
        connection.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        connection.commit()
        return "", 204

    return app