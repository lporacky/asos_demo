import pytest

from app import create_app


@pytest.fixture
def app(tmp_path):
    return create_app(
        {
            "TESTING": True,
            "DATABASE": str(tmp_path / "test.db"),
        }
    )


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def task(client):
    response = client.post("/tasks", json={"title": "Prepare demo"})
    assert response.status_code == 201
    return response.get_json()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "OK"}


def test_empty_list(client):
    response = client.get("/tasks")
    assert response.status_code == 200
    assert response.get_json() == []


def test_create_and_read_task(client):
    response = client.post("/tasks", json={"title": "  Prepare demo  "})
    assert response.status_code == 201

    task = response.get_json()
    assert task == {
        "id": 1,
        "title": "Prepare demo",
        "completed": False,
    }
    assert response.headers["Location"] == "/tasks/1"

    detail = client.get(response.headers["Location"])
    assert detail.status_code == 200
    assert detail.get_json() == task


def test_list_multiple_tasks(client):
    for title in ["First", "Second"]:
        assert client.post("/tasks", json={"title": title}).status_code == 201

    tasks = client.get("/tasks").get_json()
    assert [task["title"] for task in tasks] == ["First", "Second"]
    assert len({task["id"] for task in tasks}) == 2


@pytest.mark.parametrize("title", ["", "   ", 123, None, "x" * 121])
def test_invalid_title_is_rejected(client, title):
    response = client.post("/tasks", json={"title": title})
    assert response.status_code == 400
    assert "error" in response.get_json()
    assert client.get("/tasks").get_json() == []


@pytest.mark.parametrize(
    "payload",
    [{}, [], "text", {"title": "Demo", "completed": True}],
)
def test_invalid_create_payload(client, payload):
    response = client.post("/tasks", json=payload)
    assert response.status_code == 400
    assert client.get("/tasks").get_json() == []


def test_malformed_json(client):
    response = client.post(
        "/tasks",
        data="{broken",
        content_type="application/json",
    )
    assert response.status_code == 400


def test_non_json_request(client):
    response = client.post("/tasks", data="title=Demo")
    assert response.status_code == 415


def test_complete_and_reopen_task(client, task):
    url = f"/tasks/{task['id']}"

    for completed in [True, False]:
        response = client.patch(url, json={"completed": completed})
        assert response.status_code == 200
        assert response.get_json()["completed"] is completed
        assert client.get(url).get_json()["completed"] is completed


@pytest.mark.parametrize(
    "payload",
    [{}, {"completed": "true"}, {"completed": 1}, {"title": "Other"}, []],
)
def test_invalid_update_leaves_task_unchanged(client, task, payload):
    url = f"/tasks/{task['id']}"
    response = client.patch(url, json=payload)
    assert response.status_code == 400
    assert client.get(url).get_json() == task


def test_delete_task(client, task):
    url = f"/tasks/{task['id']}"
    response = client.delete(url)
    assert response.status_code == 204
    assert response.data == b""
    assert client.get(url).status_code == 404
    assert client.get("/tasks").get_json() == []


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_missing_task(client, method):
    response = client.open(
        "/tasks/999",
        method=method,
        json={"completed": True},
    )
    assert response.status_code == 404
    assert response.get_json() == {"error": "Task not found"}


def test_unknown_route_returns_json(client):
    response = client.get("/unknown")
    assert response.status_code == 404
    assert "error" in response.get_json()


def test_data_survives_new_app_instance(tmp_path):
    config = {
        "TESTING": True,
        "DATABASE": str(tmp_path / "persistent.db"),
    }
    first = create_app(config).test_client()
    first.post("/tasks", json={"title": "Persistent task"})

    second = create_app(config).test_client()
    tasks = second.get("/tasks").get_json()
    assert len(tasks) == 1
    assert tasks[0]["title"] == "Persistent task"