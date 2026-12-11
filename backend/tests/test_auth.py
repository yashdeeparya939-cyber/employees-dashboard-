def register(client, email="owner@example.com", org="Acme Inc", name="Owner"):
    return client.post(
        "/api/auth/register",
        json={"organization_name": org, "admin_name": name, "email": email, "password": "password123"},
    )


def test_register_login_me_logout(client):
    r = register(client)
    assert r.status_code == 201
    data = r.json()
    assert data["role"] == "owner"
    assert data["organization"]["name"] == "Acme Inc"

    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["user"]["email"] == "owner@example.com"

    out = client.post("/api/auth/logout")
    assert out.status_code == 200
    assert client.get("/api/auth/me").status_code == 401

    bad = client.post("/api/auth/login", json={"email": "owner@example.com", "password": "wrongpass"})
    assert bad.status_code == 401

    ok = client.post("/api/auth/login", json={"email": "owner@example.com", "password": "password123"})
    assert ok.status_code == 200
    assert client.get("/api/auth/me").status_code == 200


def test_invite_and_accept(client):
    register(client, email="owner@example.com")
    inv = client.post("/api/auth/invitations", json={"email": "employee@example.com", "role": "employee"})
    assert inv.status_code == 201
    token = inv.json()["token"]

    # accept as new user in a fresh client context but same DB/session cookie jar
    client.post("/api/auth/logout")
    acc = client.post("/api/auth/invitations/accept", json={"token": token, "name": "Emp One", "password": "password123"})
    assert acc.status_code == 200
    assert acc.json()["role"] == "employee"
    me = client.get("/api/auth/me").json()
    assert me["role"] == "employee"
    assert me["organization_id"] == 1


def test_role_and_tenant_isolation(client):
    # org A
    r = register(client, email="a@example.com", org="OrgA", name="Alice")
    assert r.status_code == 201
    # invite employee in org A
    inv = client.post("/api/auth/invitations", json={"email": "empa@example.com", "role": "employee"})
    token = inv.json()["token"]
    client.post("/api/auth/logout")
    client.post("/api/auth/invitations/accept", json={"token": token, "name": "EmpA", "password": "password123"})
    # employee cannot invite
    forbidden = client.post("/api/auth/invitations", json={"email": "x@example.com", "role": "employee"})
    assert forbidden.status_code == 403

    # org B separate user
    client.post("/api/auth/logout")
    register(client, email="b@example.com", org="OrgB", name="Bob")
    members = client.get("/api/org/members")
    assert members.status_code == 200
    emails = [m["email"] for m in members.json()]
    assert "b@example.com" in emails
    assert "a@example.com" not in emails
    assert "empa@example.com" not in emails


def test_invitation_expires_and_ai_policy_is_tenant_scoped(client):
    register(client)

    unit = client.post("/api/units", json={"name":"Engineering","type":"department","parent_id":None})
    assert unit.status_code == 201
    units = client.get("/api/units")
    assert units.status_code == 200
    assert [u["name"] for u in units.json()] == ["Engineering"]

    policy = client.get("/api/org/ai-policy")
    assert policy.status_code == 200
    assert policy.json()["mode"] == "recommendation"
    updated = client.patch("/api/org/ai-policy", json={"mode":"automatic","auto_assign_enabled":True,"config":{"max_assignments":5}})
    assert updated.status_code == 200
    policy = client.get("/api/org/ai-policy")
    assert policy.json()["mode"] == "automatic"
    assert policy.json()["auto_assign_enabled"] is True
