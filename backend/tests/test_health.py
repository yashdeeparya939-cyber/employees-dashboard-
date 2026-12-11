from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_example() -> None:
    response = client.get("/api/example")
    assert response.status_code == 200
    assert response.json()["message"]


def test_unknown_api_path_returns_404() -> None:
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404


def test_path_traversal_cannot_read_env() -> None:
    for path in ("/..%2f..%2f.env", "/%2e%2e/%2e%2e/.env", "/../../.env"):
        response = client.get(path)
        assert "OPENROUTER_API_KEY" not in response.text
        assert response.headers.get("content-type", "").startswith("text/html")
