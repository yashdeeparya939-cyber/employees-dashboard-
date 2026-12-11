import json
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..auth import AuthContext, get_org_context, require_min_role, visible_user_ids
from ..db import get_conn
from ..security import utc_now_iso

router = APIRouter(prefix="/api", tags=["workforce"])


def _audit(conn, org_id, actor_id, action, entity_type, entity_id, details=None):
    conn.execute(
        "INSERT INTO audit_events (organization_id, actor_user_id, action, entity_type, entity_id, details_json) VALUES (?,?,?,?,?,?)",
        (org_id, actor_id, action, entity_type, str(entity_id) if entity_id is not None else None, json.dumps(details) if details else None),
    )


def _scoped_user(conn, org_id, user_id):
    row = conn.execute(
        "SELECT u.id, u.name, u.email, m.role FROM memberships m JOIN users u ON u.id=m.user_id WHERE m.organization_id=? AND m.user_id=?",
        (org_id, user_id),
    ).fetchone()
    return dict(row) if row else None


def _weekly_capacity_hours(start: str | None, end: str | None) -> float:
    if not start or not end:
        return 40.0
    try:
        sh, sm = (int(x) for x in start.split(":")[:2])
        eh, em = (int(x) for x in end.split(":")[:2])
    except (ValueError, AttributeError):
        return 40.0
    hours = ((eh * 60 + em) - (sh * 60 + sm)) / 60.0
    if hours <= 0:
        return 40.0
    return round(hours * 5, 1)


def _leave_conflict(conn, org_id: int, user_id: int, deadline: str | None) -> bool:
    """True when approved leave overlaps the work window [today, deadline]."""
    window_end = deadline or utc_now_iso()[:10]
    row = conn.execute(
        """
        SELECT COUNT(*) AS c FROM leave_requests
        WHERE organization_id=? AND user_id=? AND status='approved'
          AND date(end_date) >= date('now') AND date(start_date) <= date(?)
        """,
        (org_id, user_id, window_end),
    ).fetchone()
    return row["c"] > 0


def _validate_assignee(conn, ctx: AuthContext, assignee_user_id: int | None, deadline: str | None, check_leave: bool = True) -> None:
    if assignee_user_id is None:
        return
    if not _scoped_user(conn, ctx.organization_id, assignee_user_id):
        raise HTTPException(status_code=400, detail="Invalid assignee")
    scope = visible_user_ids(conn, ctx)
    if scope is not None and assignee_user_id not in scope:
        raise HTTPException(status_code=403, detail="Assignee is outside your managed scope")
    if check_leave and _leave_conflict(conn, ctx.organization_id, assignee_user_id, deadline):
        raise HTTPException(status_code=409, detail="Cannot assign work during approved leave")


def _require_task_access(conn, ctx: AuthContext, task) -> None:
    assignee = task["assignee_user_id"]
    if ctx.role == "employee":
        if assignee != ctx.user_id:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return
    scope = visible_user_ids(conn, ctx)
    if scope is not None and assignee is not None and assignee not in scope and assignee != ctx.user_id:
        raise HTTPException(status_code=403, detail="Insufficient permissions")


class UnitIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    type: str = Field(min_length=2, max_length=40)
    parent_id: int | None = None


class UnitUpdate(BaseModel):
    manager_user_id: int | None = None


class TaskIn(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str | None = None
    required_skills: list[str] = []
    effort_hours: float | None = Field(default=None, ge=0)
    priority: str = Field(default="medium", pattern="^(low|medium|high|urgent)$")
    deadline: str | None = None
    assignee_user_id: int | None = None


class TaskUpdateIn(BaseModel):
    status: str = Field(pattern="^(assigned|in_progress|blocked|completed)$")
    note: str | None = None


class AssignIn(BaseModel):
    assignee_user_id: int | None


class LeaveIn(BaseModel):
    start_date: str
    end_date: str
    reason: str | None = None


class LeaveDecision(BaseModel):
    status: str = Field(pattern="^(approved|rejected)$")


class ProfileIn(BaseModel):
    title: str | None = None
    org_unit_id: int | None = None
    timezone: str = "UTC"
    work_hours_start: str | None = None
    work_hours_end: str | None = None
    skills: list[str] = []
    presence_status: str = Field(default="offline", pattern="^(online|offline)$")


@router.get("/units")
def list_units(limit: int = Query(default=200, ge=1, le=500), offset: int = Query(default=0, ge=0), ctx: AuthContext = Depends(get_org_context)):
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM org_units WHERE organization_id=? ORDER BY id LIMIT ? OFFSET ?",
            (ctx.organization_id, limit, offset),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@router.post("/units", status_code=201)
def create_unit(payload: UnitIn, ctx: AuthContext = Depends(require_min_role("admin"))):
    conn = get_conn()
    try:
        if payload.parent_id is not None:
            parent = conn.execute("SELECT id FROM org_units WHERE id=? AND organization_id=?", (payload.parent_id, ctx.organization_id)).fetchone()
            if not parent:
                raise HTTPException(status_code=400, detail="Invalid parent unit")
        cur = conn.execute(
            "INSERT INTO org_units (organization_id,parent_id,name,type) VALUES (?,?,?,?)",
            (ctx.organization_id, payload.parent_id, payload.name.strip(), payload.type.strip().lower()),
        )
        _audit(conn, ctx.organization_id, ctx.user_id, "unit.create", "org_unit", cur.lastrowid, payload.model_dump())
        conn.commit()
        row = conn.execute("SELECT * FROM org_units WHERE id=? AND organization_id=?", (cur.lastrowid, ctx.organization_id)).fetchone()
        return dict(row)
    finally:
        conn.close()


@router.patch("/units/{unit_id}")
def update_unit(unit_id: int, payload: UnitUpdate, ctx: AuthContext = Depends(require_min_role("admin"))):
    conn = get_conn()
    try:
        unit = conn.execute("SELECT * FROM org_units WHERE id=? AND organization_id=?", (unit_id, ctx.organization_id)).fetchone()
        if not unit:
            raise HTTPException(status_code=404, detail="Unit not found")
        if payload.manager_user_id is not None and not _scoped_user(conn, ctx.organization_id, payload.manager_user_id):
            raise HTTPException(status_code=400, detail="Invalid manager")
        conn.execute(
            "UPDATE org_units SET manager_user_id=?, updated_at=CURRENT_TIMESTAMP WHERE id=? AND organization_id=?",
            (payload.manager_user_id, unit_id, ctx.organization_id),
        )
        _audit(conn, ctx.organization_id, ctx.user_id, "unit.update", "org_unit", unit_id, payload.model_dump())
        conn.commit()
        row = conn.execute("SELECT * FROM org_units WHERE id=? AND organization_id=?", (unit_id, ctx.organization_id)).fetchone()
        return dict(row)
    finally:
        conn.close()


@router.get("/tasks")
def list_tasks(status: str | None = Query(default=None), assignee_user_id: int | None = Query(default=None),
               limit: int = Query(default=200, ge=1, le=500), offset: int = Query(default=0, ge=0),
               ctx: AuthContext = Depends(get_org_context)):
    conn = get_conn()
    try:
        q = "SELECT * FROM tasks WHERE organization_id=?"
        args: list = [ctx.organization_id]
        if ctx.role == "employee":
            q += " AND assignee_user_id=?"
            args.append(ctx.user_id)
        else:
            scope = visible_user_ids(conn, ctx)
            if scope is not None:
                marks = ",".join("?" * len(scope))
                q += f" AND (assignee_user_id IN ({marks}) OR assignee_user_id IS NULL)"
                args.extend(scope)
            if assignee_user_id is not None:
                q += " AND assignee_user_id=?"
                args.append(assignee_user_id)
        if status:
            q += " AND status=?"
            args.append(status)
        q += " ORDER BY CASE priority WHEN 'urgent' THEN 1 WHEN 'high' THEN 2 WHEN 'medium' THEN 3 ELSE 4 END, deadline IS NULL, deadline, id DESC LIMIT ? OFFSET ?"
        args.extend([limit, offset])
        rows = conn.execute(q, args).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@router.post("/tasks", status_code=201)
def create_task(payload: TaskIn, ctx: AuthContext = Depends(require_min_role("team_leader"))):
    conn = get_conn()
    try:
        _validate_assignee(conn, ctx, payload.assignee_user_id, payload.deadline)
        cur = conn.execute(
            """INSERT INTO tasks (organization_id,title,description,required_skills_json,effort_hours,priority,deadline,status,assignee_user_id,created_by_user_id)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (ctx.organization_id, payload.title.strip(), payload.description, json.dumps(payload.required_skills), payload.effort_hours,
             payload.priority, payload.deadline, "assigned", payload.assignee_user_id, ctx.user_id),
        )
        task_id = cur.lastrowid
        conn.execute(
            "INSERT INTO task_updates (organization_id,task_id,actor_user_id,old_status,new_status,note) VALUES (?,?,?,?,?,?)",
            (ctx.organization_id, task_id, ctx.user_id, None, "assigned", "Task created"),
        )
        _audit(conn, ctx.organization_id, ctx.user_id, "task.create", "task", task_id, {"assignee_user_id": payload.assignee_user_id})
        conn.commit()
        row = conn.execute("SELECT * FROM tasks WHERE id=? AND organization_id=?", (task_id, ctx.organization_id)).fetchone()
        return dict(row)
    finally:
        conn.close()


@router.post("/tasks/{task_id}/assign")
def assign_task(task_id: int, payload: AssignIn, ctx: AuthContext = Depends(require_min_role("team_leader"))):
    conn = get_conn()
    try:
        task = conn.execute(
            "SELECT * FROM tasks WHERE id=? AND organization_id=?",
            (task_id, ctx.organization_id),
        ).fetchone()
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")
        _require_task_access(conn, ctx, task)
        _validate_assignee(conn, ctx, payload.assignee_user_id, task["deadline"])
        conn.execute(
            "UPDATE tasks SET assignee_user_id=?, updated_at=CURRENT_TIMESTAMP WHERE id=? AND organization_id=?",
            (payload.assignee_user_id, task_id, ctx.organization_id),
        )
        conn.execute(
            "INSERT INTO task_updates (organization_id,task_id,actor_user_id,old_status,new_status,note) VALUES (?,?,?,?,?,?)",
            (ctx.organization_id, task_id, ctx.user_id, task["status"], task["status"], "Task reassigned"),
        )
        _audit(
            conn,
            ctx.organization_id,
            ctx.user_id,
            "task.assign",
            "task",
            task_id,
            {"assignee_user_id": payload.assignee_user_id},
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM tasks WHERE id=? AND organization_id=?",
            (task_id, ctx.organization_id),
        ).fetchone()
        return dict(row)
    finally:
        conn.close()


@router.patch("/tasks/{task_id}")
def update_task(task_id: int, payload: TaskIn, ctx: AuthContext = Depends(require_min_role("team_leader"))):
    conn = get_conn()
    try:
        task = conn.execute("SELECT * FROM tasks WHERE id=? AND organization_id=?", (task_id, ctx.organization_id)).fetchone()
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")
        _require_task_access(conn, ctx, task)
        _validate_assignee(
            conn, ctx, payload.assignee_user_id, payload.deadline,
            check_leave=payload.assignee_user_id != task["assignee_user_id"],
        )
        conn.execute(
            """UPDATE tasks SET title=?,description=?,required_skills_json=?,effort_hours=?,priority=?,deadline=?,assignee_user_id=?,updated_at=CURRENT_TIMESTAMP
               WHERE id=? AND organization_id=?""",
            (payload.title.strip(), payload.description, json.dumps(payload.required_skills), payload.effort_hours, payload.priority,
             payload.deadline, payload.assignee_user_id, task_id, ctx.organization_id),
        )
        _audit(conn, ctx.organization_id, ctx.user_id, "task.update", "task", task_id, payload.model_dump())
        conn.commit()
        row = conn.execute("SELECT * FROM tasks WHERE id=? AND organization_id=?", (task_id, ctx.organization_id)).fetchone()
        return dict(row)
    finally:
        conn.close()


@router.post("/tasks/{task_id}/status")
def update_task_status(task_id: int, payload: TaskUpdateIn, ctx: AuthContext = Depends(get_org_context)):
    conn = get_conn()
    try:
        task = conn.execute("SELECT * FROM tasks WHERE id=? AND organization_id=?", (task_id, ctx.organization_id)).fetchone()
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")
        _require_task_access(conn, ctx, task)
        conn.execute("UPDATE tasks SET status=?, updated_at=CURRENT_TIMESTAMP WHERE id=? AND organization_id=?", (payload.status, task_id, ctx.organization_id))
        conn.execute(
            "INSERT INTO task_updates (organization_id,task_id,actor_user_id,old_status,new_status,note) VALUES (?,?,?,?,?,?)",
            (ctx.organization_id, task_id, ctx.user_id, task["status"], payload.status, payload.note),
        )
        _audit(conn, ctx.organization_id, ctx.user_id, "task.status", "task", task_id, {"from": task["status"], "to": payload.status})
        conn.commit()
        row = conn.execute("SELECT * FROM tasks WHERE id=? AND organization_id=?", (task_id, ctx.organization_id)).fetchone()
        return dict(row)
    finally:
        conn.close()


@router.get("/tasks/{task_id}/updates")
def task_updates(task_id: int, ctx: AuthContext = Depends(get_org_context)):
    conn = get_conn()
    try:
        task = conn.execute("SELECT * FROM tasks WHERE id=? AND organization_id=?", (task_id, ctx.organization_id)).fetchone()
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")
        _require_task_access(conn, ctx, task)
        rows = conn.execute("SELECT * FROM task_updates WHERE task_id=? AND organization_id=? ORDER BY id DESC", (task_id, ctx.organization_id)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@router.get("/leave")
def list_leave(limit: int = Query(default=200, ge=1, le=500), offset: int = Query(default=0, ge=0), ctx: AuthContext = Depends(get_org_context)):
    conn = get_conn()
    try:
        scope = visible_user_ids(conn, ctx)
        if scope is None:
            where = "lr.organization_id=?"
            args: list = [ctx.organization_id]
        else:
            marks = ",".join("?" * len(scope))
            where = f"lr.organization_id=? AND lr.user_id IN ({marks})"
            args = [ctx.organization_id, *scope]
        rows = conn.execute(
            f"""SELECT lr.*, u.name as user_name, u.email as user_email FROM leave_requests lr
                JOIN users u ON u.id=lr.user_id WHERE {where} ORDER BY lr.created_at DESC LIMIT ? OFFSET ?""",
            [*args, limit, offset],
        ).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            is_self = d["user_id"] == ctx.user_id
            is_reviewer = ctx.role in ("owner", "admin", "department_manager", "team_leader")
            if not (is_self or is_reviewer):
                d["reason"] = None
            result.append(d)
        return result
    finally:
        conn.close()


@router.post("/leave", status_code=201)
def create_leave(payload: LeaveIn, ctx: AuthContext = Depends(get_org_context)):
    if payload.end_date < payload.start_date:
        raise HTTPException(status_code=400, detail="end_date must be on or after start_date")
    conn = get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO leave_requests (organization_id,user_id,start_date,end_date,reason,status) VALUES (?,?,?,?,?, 'pending')",
            (ctx.organization_id, ctx.user_id, payload.start_date, payload.end_date, payload.reason),
        )
        _audit(conn, ctx.organization_id, ctx.user_id, "leave.create", "leave_request", cur.lastrowid, {"start": payload.start_date, "end": payload.end_date})
        conn.commit()
        row = conn.execute("SELECT * FROM leave_requests WHERE id=? AND organization_id=?", (cur.lastrowid, ctx.organization_id)).fetchone()
        return dict(row)
    finally:
        conn.close()


@router.post("/leave/{leave_id}/decision")
def decide_leave(leave_id: int, payload: LeaveDecision, ctx: AuthContext = Depends(require_min_role("team_leader"))):
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM leave_requests WHERE id=? AND organization_id=?", (leave_id, ctx.organization_id)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Leave request not found")
        if row["status"] != "pending":
            raise HTTPException(status_code=409, detail="Leave request has already been decided")
        scope = visible_user_ids(conn, ctx)
        if scope is not None and row["user_id"] not in scope:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        conn.execute(
            "UPDATE leave_requests SET status=?, reviewed_by_user_id=?, reviewed_at=CURRENT_TIMESTAMP WHERE id=? AND organization_id=?",
            (payload.status, ctx.user_id, leave_id, ctx.organization_id),
        )
        _audit(conn, ctx.organization_id, ctx.user_id, "leave.decision", "leave_request", leave_id, {"status": payload.status})
        conn.commit()
        row = conn.execute("SELECT * FROM leave_requests WHERE id=? AND organization_id=?", (leave_id, ctx.organization_id)).fetchone()
        return dict(row)
    finally:
        conn.close()


@router.get("/availability/summary")
def availability_summary(ctx: AuthContext = Depends(require_min_role("team_leader"))):
    conn = get_conn()
    try:
        scope = visible_user_ids(conn, ctx)
        if scope is None:
            where = "m.organization_id=?"
            args: list = [ctx.organization_id]
        else:
            marks = ",".join("?" * len(scope))
            where = f"m.organization_id=? AND u.id IN ({marks})"
            args = [ctx.organization_id, *scope]
        members = conn.execute(
            f"""SELECT u.id, u.name, u.email, m.role,
                      p.presence_status, p.work_hours_start, p.work_hours_end, p.timezone, p.title, p.org_unit_id
               FROM memberships m
               JOIN users u ON u.id=m.user_id
               LEFT JOIN employee_profiles p ON p.user_id=u.id AND p.organization_id=m.organization_id
               WHERE {where} ORDER BY u.name""",
            args,
        ).fetchall()
        open_tasks = {
            r["assignee_user_id"]: r
            for r in conn.execute(
                """SELECT assignee_user_id, COUNT(*) as c, COALESCE(SUM(effort_hours),0) as hrs
                   FROM tasks WHERE organization_id=? AND status!='completed' AND assignee_user_id IS NOT NULL
                   GROUP BY assignee_user_id""",
                (ctx.organization_id,),
            ).fetchall()
        }
        leave_counts = {
            r["user_id"]: r
            for r in conn.execute(
                """SELECT user_id,
                          SUM(CASE WHEN status='approved' AND date(end_date) >= date('now') THEN 1 ELSE 0 END) as approved,
                          SUM(CASE WHEN status='pending' THEN 1 ELSE 0 END) as pending
                   FROM leave_requests WHERE organization_id=? GROUP BY user_id""",
                (ctx.organization_id,),
            ).fetchall()
        }
        result = []
        for m in members:
            open_row = open_tasks.get(m["id"])
            leave_row = leave_counts.get(m["id"])
            approved_leave = leave_row["approved"] if leave_row else 0
            pending_leave = leave_row["pending"] if leave_row else 0
            hrs = float(open_row["hrs"] or 0) if open_row else 0.0
            capacity_hours = _weekly_capacity_hours(m["work_hours_start"], m["work_hours_end"])
            workload = min(100, int((hrs / capacity_hours) * 100)) if capacity_hours else 0
            if approved_leave > 0:
                schedule_status = "on_leave"
            elif workload >= 80:
                schedule_status = "busy"
            else:
                schedule_status = "available"
            result.append({
                "user_id": m["id"], "name": m["name"], "email": m["email"], "role": m["role"],
                "title": m["title"], "org_unit_id": m["org_unit_id"],
                "presence_status": m["presence_status"] or "offline",
                "schedule_status": schedule_status,
                "open_tasks": open_row["c"] if open_row else 0,
                "workload_percent": workload,
                "pending_leave": pending_leave,
                "timezone": m["timezone"] or "UTC",
                "work_hours_start": m["work_hours_start"], "work_hours_end": m["work_hours_end"],
            })
        return result
    finally:
        conn.close()


@router.get("/me/profile")
def get_my_profile(ctx: AuthContext = Depends(get_org_context)):
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM employee_profiles WHERE organization_id=? AND user_id=?", (ctx.organization_id, ctx.user_id)).fetchone()
        skills = []
        if row:
            skills = [r["name"] for r in conn.execute(
                """SELECT s.name FROM employee_skills es JOIN skills s ON s.id=es.skill_id
                   WHERE es.employee_profile_id=? AND es.organization_id=? ORDER BY s.name""",
                (row["id"], ctx.organization_id),
            ).fetchall()]
        return {"profile": dict(row) if row else None, "skills": skills}
    finally:
        conn.close()


@router.put("/me/profile")
def upsert_my_profile(payload: ProfileIn, ctx: AuthContext = Depends(get_org_context)):
    conn = get_conn()
    try:
        if payload.org_unit_id is not None:
            unit = conn.execute(
                "SELECT id FROM org_units WHERE id=? AND organization_id=?",
                (payload.org_unit_id, ctx.organization_id),
            ).fetchone()
            if not unit:
                raise HTTPException(status_code=400, detail="Invalid organization unit")
        existing = conn.execute("SELECT id FROM employee_profiles WHERE organization_id=? AND user_id=?", (ctx.organization_id, ctx.user_id)).fetchone()
        if existing:
            conn.execute(
                """UPDATE employee_profiles SET title=?, org_unit_id=?, timezone=?, work_hours_start=?, work_hours_end=?, presence_status=?, updated_at=CURRENT_TIMESTAMP
                   WHERE id=? AND organization_id=?""",
                (payload.title, payload.org_unit_id, payload.timezone, payload.work_hours_start, payload.work_hours_end, payload.presence_status, existing["id"], ctx.organization_id),
            )
            profile_id = existing["id"]
        else:
            cur = conn.execute(
                """INSERT INTO employee_profiles (organization_id,user_id,org_unit_id,title,work_email,timezone,work_hours_start,work_hours_end,presence_status)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                (ctx.organization_id, ctx.user_id, payload.org_unit_id, payload.title, ctx.email, payload.timezone, payload.work_hours_start, payload.work_hours_end, payload.presence_status),
            )
            profile_id = cur.lastrowid
        conn.execute("DELETE FROM employee_skills WHERE employee_profile_id=? AND organization_id=?", (profile_id, ctx.organization_id))
        for name in payload.skills:
            name = name.strip().lower()
            if not name:
                continue
            conn.execute("INSERT OR IGNORE INTO skills (organization_id,name) VALUES (?,?)", (ctx.organization_id, name))
            skill = conn.execute("SELECT id FROM skills WHERE organization_id=? AND name=?", (ctx.organization_id, name)).fetchone()
            conn.execute("INSERT OR IGNORE INTO employee_skills (organization_id,employee_profile_id,skill_id) VALUES (?,?,?)", (ctx.organization_id, profile_id, skill["id"]))
        _audit(conn, ctx.organization_id, ctx.user_id, "profile.upsert", "employee_profile", profile_id, {"skills": payload.skills})
        conn.commit()
        return {"ok": True, "id": profile_id}
    finally:
        conn.close()


@router.get("/audit")
def list_audit(limit: int = 50, ctx: AuthContext = Depends(require_min_role("admin"))):
    conn = get_conn()
    try:
        rows = conn.execute("SELECT * FROM audit_events WHERE organization_id=? ORDER BY id DESC LIMIT ?", (ctx.organization_id, min(limit, 200))).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
