from app.main import app
from fastapi.testclient import TestClient


def register(client, email="owner@example.com"):
    return client.post("/api/auth/register", json={"organization_name":"Acme","admin_name":"Alice Owner","email":email,"password":"password123"})


def test_ai_recommend_mocked(client, monkeypatch):
    register(client)
    profile = client.put("/api/me/profile", json={
        "title":"Owner",
        "timezone":"UTC",
        "work_hours_start":"09:00",
        "work_hours_end":"17:00",
        "skills":["python"],
        "presence_status":"offline",
    })
    assert profile.status_code == 200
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


def test_automatic_assignment_requires_enabled_policy(client, monkeypatch):
    register(client)
    task = client.post("/api/tasks", json={"title":"Policy task","effort_hours":2,"priority":"medium","assignee_user_id":None})
    assert task.status_code == 201

    denied = client.post("/api/ai/recommend", json={"task_id":task.json()["id"],"mode":"automatic"})
    assert denied.status_code == 403


def test_chat_context_is_role_scoped(client, monkeypatch):
    import json as jsonlib

    register(client)  # owner@example.com
    client.post("/api/tasks", json={"title":"Secret Owner Task","effort_hours":2,"priority":"medium","assignee_user_id":None})
    inv = client.post("/api/auth/invitations", json={"email":"emp@chat.com","role":"employee"}).json()
    client.post("/api/auth/logout")
    client.post("/api/auth/invitations/accept", json={"token":inv["token"],"name":"Emp Chat","password":"password123"})

    captured = {}
    def fake(messages, response_format=None, timeout=30.0):
        captured["messages"] = messages
        return {"content": "ok"}
    monkeypatch.setattr("app.routers.ai.chat_completion", fake)

    r = client.post("/api/ai/chat", json={"message":"What tasks exist?"})
    assert r.status_code == 200
    blob = jsonlib.dumps(captured["messages"])
    assert "Secret Owner Task" not in blob
    assert "owner@example.com" not in blob

    # owner sees the org context
    client.post("/api/auth/logout")
    client.post("/api/auth/login", json={"email":"owner@example.com","password":"password123"})
    r = client.post("/api/ai/chat", json={"message":"What tasks exist?"})
    assert r.status_code == 200
    blob = jsonlib.dumps(captured["messages"])
    assert "Secret Owner Task" in blob


def test_chat_history_persists_and_is_user_scoped(client, monkeypatch):
    import json as jsonlib

    register(client)  # owner
    inv = client.post("/api/auth/invitations", json={"email":"emp@hist.com","role":"employee"}).json()

    def fake(messages, response_format=None, timeout=30.0):
        return {"content": "You have no assigned tasks."}
    monkeypatch.setattr("app.routers.ai.chat_completion", fake)

    r = client.post("/api/ai/chat", json={"message":"What are my tasks?"})
    assert r.status_code == 200
    assert r.json()["reply"] == "You have no assigned tasks."

    history = client.get("/api/ai/chat/history").json()
    assert [m["role"] for m in history] == ["user", "assistant"]
    assert history[0]["content"] == "What are my tasks?"
    assert history[1]["content"] == "You have no assigned tasks."

    # second turn includes prior history in the prompt
    captured = {}
    def fake2(messages, response_format=None, timeout=30.0):
        captured["messages"] = messages
        return {"content": "Still none."}
    monkeypatch.setattr("app.routers.ai.chat_completion", fake2)
    client.post("/api/ai/chat", json={"message":"Are you sure?"})
    roles = [m["role"] for m in captured["messages"]]
    contents = [m["content"] for m in captured["messages"]]
    assert "What are my tasks?" in contents
    assert "You have no assigned tasks." in contents
    assert roles[0] == "system" and roles[-1] == "user"

    # another user cannot read this history
    client.post("/api/auth/logout")
    client.post("/api/auth/invitations/accept", json={"token": inv["token"], "name": "Emp Hist", "password": "password123"})
    assert client.get("/api/ai/chat/history").json() == []
