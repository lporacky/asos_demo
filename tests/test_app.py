import pytest

from app import create_app


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def test_home_message(client, monkeypatch):
    monkeypatch.setenv("MESSAGE", "Hello from Terraform")
    response = client.get("/")
    assert response.status_code == 200
    assert response.get_json() == {"message": "Hello from Terraform"}


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "OK"}


@pytest.mark.parametrize("a,b,result", [(2, 3, 5), (-4, 1, -3), (0, 0, 0)])
def test_add(client, a, b, result):
    response = client.get(f"/add?a={a}&b={b}")
    assert response.status_code == 200
    assert response.get_json() == {"result": result}


@pytest.mark.parametrize("query", ["a=text&b=3", "a=2", "a=1.5&b=2"])
def test_invalid_input(client, query):
    response = client.get(f"/add?{query}")
    assert response.status_code == 400
    assert response.get_json() == {"error": "Provide integers a and b"}
