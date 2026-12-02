import json
import sys
import time
from urllib.error import URLError
from urllib.request import Request, urlopen

BASE_URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080"


def call(method, path, payload=None):
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(
        f"{BASE_URL}{path}",
        data=body,
        headers={"Content-Type": "application/json"},
        method=method,
    )
    with urlopen(request, timeout=2) as response:
        raw = response.read()
        return response.status, json.loads(raw) if raw else None


def main():
    for _ in range(30):
        try:
            status, health = call("GET", "/health")
            if status == 200 and health == {"status": "OK"}:
                break
        except (URLError, TimeoutError, ConnectionError) as error:
            print(f"Waiting for application: {error}", flush=True)
        time.sleep(1)
    else:
        raise RuntimeError("Application did not become healthy")

    status, task = call("POST", "/tasks", {"title": "Smoke test"})
    assert status == 201
    assert task["title"] == "Smoke test"
    assert task["completed"] is False

    path = f"/tasks/{task['id']}"

    status, saved = call("GET", path)
    assert status == 200
    assert saved == task

    status, updated = call("PATCH", path, {"completed": True})
    assert status == 200
    assert updated["completed"] is True

    status, saved = call("GET", path)
    assert status == 200
    assert saved["completed"] is True

    status, _ = call("DELETE", path)
    assert status == 204

    status, tasks = call("GET", "/tasks")
    assert status == 200
    assert all(item["id"] != task["id"] for item in tasks)

    print("Smoke test passed: health, create, read, update, delete")


if __name__ == "__main__":
    main()