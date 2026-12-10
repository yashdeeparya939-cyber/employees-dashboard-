def reg(client, email, org, name, password="password123"):
    return client.post("/api/auth/register", json={"organization_name": org, "admin_name": name, "email": email, "password": password})


def login(client, email, password="password123"):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_tasks_leave_availability_and_tenant_scope(client):
    # Org A owner
    r = reg(client, "owner@a.com", "OrgA", "Alice Owner")
    assert r.status_code == 201
    # invite employee
    inv = client.post("/api/auth/invitations", json={"email": "emp@a.com", "role": "employee"}).json()
    client.post("/api/auth/logout")
    client.post("/api/auth/invitations/accept", json={"token": inv["token"], "name": "Emp A", "password": "password123"})
    emp_me = client.get("/api/auth/me").json()
    emp_id = emp_me["user"]["id"]

    # login owner, create task assigned to employee
    client.post("/api/auth/logout")
    login(client, "owner@a.com")
    t = client.post("/api/tasks", json={"title": "Ship API", "description": "d", "required_skills": ["python"], "effort_hours": 8, "priority": "high", "deadline": "2026-12-20", "assignee_user_id": emp_id})
    assert t.status_code == 201
    task_id = t.json()["id"]

    # employee sees own task and can update status
    client.post("/api/auth/logout")
    login(client, "emp@a.com")
    my_tasks = client.get("/api/tasks")
    assert my_tasks.status_code == 200
    assert len(my_tasks.json()) == 1
    upd = client.post(f"/api/tasks/{task_id}/status", json={"status": "in_progress", "note": "working"})
    assert upd.status_code == 200
    assert upd.json()["status"] == "in_progress"

    # employee submits leave
    lr = client.post("/api/leave", json={"start_date": "2026-12-24", "end_date": "2026-12-25", "reason": "Family"})
    assert lr.status_code == 201
    leave_id = lr.json()["id"]

    # manager/owner approves and sees summary
    client.post("/api/auth/logout")
    login(client, "owner@a.com")
    dec = client.post(f"/api/leave/{leave_id}/decision", json={"status": "approved"})
    assert dec.status_code == 200
    summ = client.get("/api/availability/summary")
    assert summ.status_code == 200
    rows = summ.json()
    emp_row = [r for r in rows if r["user_id"] == emp_id][0]
    assert emp_row["schedule_status"] == "on_leave"

    # Org B cannot see Org A tasks
    client.post("/api/auth/logout")
    reg(client, "owner@b.com", "OrgB", "Bob Owner")
    tasks_b = client.get("/api/tasks").json()
    assert tasks_b == []
