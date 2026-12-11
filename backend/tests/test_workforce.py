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


def test_assignment_is_blocked_during_approved_leave(client):
    reg(client, "owner@leave.com", "Leave Org", "Owner")
    invitation = client.post(
        "/api/auth/invitations",
        json={"email": "employee@leave.com", "role": "employee"},
    ).json()
    client.post("/api/auth/logout")
    client.post(
        "/api/auth/invitations/accept",
        json={"token": invitation["token"], "name": "Employee", "password": "password123"},
    )
    employee_id = client.get("/api/auth/me").json()["user"]["id"]
    client.post("/api/auth/logout")
    login(client, "owner@leave.com")

    task = client.post(
        "/api/tasks",
        json={"title": "Blocked assignment", "effort_hours": 2, "deadline": "2026-12-21", "assignee_user_id": None},
    )
    assert task.status_code == 201

    client.post("/api/auth/logout")
    login(client, "employee@leave.com")
    leave = client.post(
        "/api/leave",
        json={"start_date": "2026-12-20", "end_date": "2026-12-22", "reason": "Vacation"},
    )
    assert leave.status_code == 201

    client.post("/api/auth/logout")
    login(client, "owner@leave.com")
    decision = client.post(
        f"/api/leave/{leave.json()['id']}/decision",
        json={"status": "approved"},
    )
    assert decision.status_code == 200
    assigned = client.post(
        f"/api/tasks/{task.json()['id']}/assign",
        json={"assignee_user_id": employee_id},
    )
    assert assigned.status_code == 409


def test_future_leave_allows_assignment_with_earlier_deadline(client):
    reg(client, "owner@early.com", "Early Org", "Owner")
    inv = client.post("/api/auth/invitations", json={"email": "emp@early.com", "role": "employee"}).json()
    client.post("/api/auth/logout")
    client.post("/api/auth/invitations/accept", json={"token": inv["token"], "name": "Employee", "password": "password123"})
    employee_id = client.get("/api/auth/me").json()["user"]["id"]

    client.post("/api/auth/logout")
    login(client, "owner@early.com")
    task = client.post(
        "/api/tasks",
        json={"title": "Early deadline", "effort_hours": 2, "deadline": "2026-12-15", "assignee_user_id": None},
    )
    assert task.status_code == 201

    client.post("/api/auth/logout")
    login(client, "emp@early.com")
    leave = client.post("/api/leave", json={"start_date": "2026-12-20", "end_date": "2026-12-22"})
    assert leave.status_code == 201

    client.post("/api/auth/logout")
    login(client, "owner@early.com")
    assert client.post(f"/api/leave/{leave.json()['id']}/decision", json={"status": "approved"}).status_code == 200
    assigned = client.post(f"/api/tasks/{task.json()['id']}/assign", json={"assignee_user_id": employee_id})
    assert assigned.status_code == 200


def test_leave_cannot_be_decided_twice(client):
    reg(client, "owner@once.com", "Once Org", "Owner")
    leave = client.post("/api/leave", json={"start_date": "2027-01-05", "end_date": "2027-01-06"})
    assert leave.status_code == 201
    leave_id = leave.json()["id"]
    assert client.post(f"/api/leave/{leave_id}/decision", json={"status": "approved"}).status_code == 200
    again = client.post(f"/api/leave/{leave_id}/decision", json={"status": "rejected"})
    assert again.status_code == 409


def test_availability_uses_configured_work_hours(client):
    reg(client, "owner@hours.com", "Hours Org", "Owner")
    inv = client.post("/api/auth/invitations", json={"email": "emp@hours.com", "role": "employee"}).json()
    client.post("/api/auth/logout")
    client.post("/api/auth/invitations/accept", json={"token": inv["token"], "name": "Employee", "password": "password123"})
    r = client.put(
        "/api/me/profile",
        json={"timezone": "UTC", "work_hours_start": "09:00", "work_hours_end": "13:00", "skills": [], "presence_status": "offline"},
    )
    assert r.status_code == 200
    employee_id = client.get("/api/auth/me").json()["user"]["id"]

    client.post("/api/auth/logout")
    login(client, "owner@hours.com")
    client.post("/api/tasks", json={"title": "Half capacity", "effort_hours": 10, "assignee_user_id": employee_id})
    rows = client.get("/api/availability/summary").json()
    emp_row = [r for r in rows if r["user_id"] == employee_id][0]
    # 4h/day * 5 days = 20h weekly capacity; 10h assigned -> 50%
    assert emp_row["workload_percent"] == 50


def test_manager_sees_only_managed_unit_scope(client):
    reg(client, "owner@scope.com", "Scope Org", "Owner")
    unit = client.post("/api/units", json={"name": "Engineering", "type": "department", "parent_id": None}).json()
    inv_tl = client.post("/api/auth/invitations", json={"email": "tl@scope.com", "role": "team_leader"}).json()
    inv_e1 = client.post("/api/auth/invitations", json={"email": "emp1@scope.com", "role": "employee"}).json()
    inv_e2 = client.post("/api/auth/invitations", json={"email": "emp2@scope.com", "role": "employee"}).json()

    client.post("/api/auth/logout")
    client.post("/api/auth/invitations/accept", json={"token": inv_e1["token"], "name": "Emp One", "password": "password123"})
    emp1_id = client.get("/api/auth/me").json()["user"]["id"]
    assert client.put("/api/me/profile", json={"timezone": "UTC", "org_unit_id": unit["id"], "skills": []}).status_code == 200

    client.post("/api/auth/logout")
    client.post("/api/auth/invitations/accept", json={"token": inv_e2["token"], "name": "Emp Two", "password": "password123"})
    emp2_id = client.get("/api/auth/me").json()["user"]["id"]

    client.post("/api/auth/logout")
    client.post("/api/auth/invitations/accept", json={"token": inv_tl["token"], "name": "Team Lead", "password": "password123"})
    tl_id = client.get("/api/auth/me").json()["user"]["id"]

    client.post("/api/auth/logout")
    login(client, "owner@scope.com")
    assert client.patch(f"/api/units/{unit['id']}", json={"manager_user_id": tl_id}).status_code == 200
    t1 = client.post("/api/tasks", json={"title": "Unit task", "assignee_user_id": emp1_id}).json()
    t2 = client.post("/api/tasks", json={"title": "Outside task", "assignee_user_id": emp2_id}).json()
    owner_ids = {t["id"] for t in client.get("/api/tasks").json()}
    assert t1["id"] in owner_ids and t2["id"] in owner_ids

    client.post("/api/auth/logout")
    login(client, "tl@scope.com")
    tl_ids = {t["id"] for t in client.get("/api/tasks").json()}
    assert t1["id"] in tl_ids
    assert t2["id"] not in tl_ids

    # cannot touch out-of-scope task
    assert client.post(f"/api/tasks/{t2['id']}/status", json={"status": "in_progress"}).status_code == 403
    # cannot assign to out-of-scope user
    assert client.post(f"/api/tasks/{t1['id']}/assign", json={"assignee_user_id": emp2_id}).status_code == 403
    # can assign within scope
    assert client.post(f"/api/tasks/{t1['id']}/assign", json={"assignee_user_id": emp1_id}).status_code == 200

    member_ids = {m["id"] for m in client.get("/api/org/members").json()}
    assert emp1_id in member_ids and tl_id in member_ids and emp2_id not in member_ids

    avail_ids = {r["user_id"] for r in client.get("/api/availability/summary").json()}
    assert emp1_id in avail_ids and emp2_id not in avail_ids

    # a manager who manages no unit sees only their own data
    client.post("/api/auth/logout")
    login(client, "owner@scope.com")
    assert client.patch(f"/api/units/{unit['id']}", json={"manager_user_id": None}).status_code == 200
    client.post("/api/auth/logout")
    login(client, "tl@scope.com")
    empty_ids = {t["id"] for t in client.get("/api/tasks").json()}
    assert t1["id"] not in empty_ids and t2["id"] not in empty_ids
