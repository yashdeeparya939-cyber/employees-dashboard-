from app.main import app
from fastapi.testclient import TestClient


def register(client, email="owner@example.com"):
    return client.post("/api/auth/register", json={"organization_name":"Acme","admin_name":"Alice Owner","email":email,"password":"password123"})


def test_ai_recommend_mocked(client, monkeypatch):
    register(client)
    # create a task
    t = client.post("/api/tasks", json={"title":"AI task","description":"d","required_skills":["python"],"effort_hours":4,"priority":"high","deadline":"2026-12-20","assignee_user_id":None})
    task_id = t.json()["id"]

    def fake_chat_completion(messages, response_format=None, timeout=30.0):
        return {"content": '{"recommended_user_id": 1, "candidates":[{"user_id":1,"score":0.9,"reason":"match"}], "explanation":"Best match.", "confidence":0.9, "needs_human_review":false}'}

    monkeypatch.setattr("app.routers.ai.chat_completion", fake_chat_completion)
    r = client.post("/api/ai/recommend", json={"task_id": task_id, "mode": "recommendation"})
    assert r.status_code == 200
    data = r.json()
    assert data["recommended_user_id"] == 1
    assert data["applied"] is False
    assert data["needs_human_review"] is False
