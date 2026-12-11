import json
import re
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..auth import AuthContext, get_org_context, require_min_role, visible_user_ids
from ..db import get_conn
from ..services.ai import AIServiceError, chat_completion, simple_connectivity_check

router = APIRouter(prefix="/api/ai", tags=["ai"])


class RecommendRequest(BaseModel):
    task_id: int
    mode: str = Field(default="recommendation", pattern="^(recommendation|automatic)$")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    task_id: int | None = None


@router.get("/health")
def ai_health(ctx: AuthContext = Depends(require_min_role("admin"))):
    try:
        return simple_connectivity_check()
    except AIServiceError as e:
        raise HTTPException(status_code=502, detail=str(e))


def _build_prompt(task: dict, candidates: list[dict]) -> list[dict]:
    system = (
        "You are a workforce assignment assistant. Return ONLY valid JSON with keys: "
        "recommended_user_id (int or null), candidates (array of {user_id, score, reason}), "
        "explanation (string), confidence (number 0-1), needs_human_review (boolean). "
        "Do not assign anyone on approved leave or outside constraints. "
        "If uncertain or no safe candidate, set recommended_user_id null and needs_human_review true."
    )
    user = {
        "task": task,
        "candidates": candidates,
        "rules": [
            "Consider skills match, workload, deadlines, approved leave, and working hours.",
            "Never assign during approved leave.",
            "Respect organization permissions and tenant boundaries (already enforced).",
            "Prefer human review when information is missing/conflicting."
        ],
    }
    return [{"role": "system", "content": system}, {"role": "user", "content": json.dumps(user)}]


def _safe_json(content: str) -> dict:
    content = content.strip()
    match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", content, re.DOTALL)
    if match:
        content = match.group(1)
    try:
        return json.loads(content)
    except Exception as e:
        raise AIServiceError("AI returned invalid JSON") from e


def _load_task_and_candidates(conn, ctx: AuthContext, task_id: int):
    task = conn.execute("SELECT * FROM tasks WHERE id=? AND organization_id=?", (task_id, ctx.organization_id)).fetchone()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    assignee = task["assignee_user_id"]
    if ctx.role == "employee":
        if assignee != ctx.user_id:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return dict(task), []
    scope = visible_user_ids(conn, ctx)
    if scope is not None and assignee is not None and assignee not in scope and assignee != ctx.user_id:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    member_where = "m.organization_id=?"
    member_args: list = [ctx.organization_id]
    if scope is not None:
        marks = ",".join("?" * len(scope))
        member_where += f" AND u.id IN ({marks})"
        member_args.extend(scope)
    members = conn.execute(
        f"""SELECT u.id, u.name, m.role, p.work_hours_start, p.work_hours_end, p.timezone, p.presence_status
           FROM memberships m JOIN users u ON u.id=m.user_id
           LEFT JOIN employee_profiles p ON p.user_id=u.id AND p.organization_id=m.organization_id
           WHERE {member_where}""",
        member_args,
    ).fetchall()
    candidates = []
    for m in members:
        open_tasks = conn.execute(
            "SELECT COUNT(*) as c, COALESCE(SUM(effort_hours),0) as hrs FROM tasks WHERE organization_id=? AND assignee_user_id=? AND status!='completed'",
            (ctx.organization_id, m["id"]),
        ).fetchone()
        deadline = task["deadline"]
        if deadline:
            approved_leave = conn.execute(
                """SELECT COUNT(*) AS c FROM leave_requests
                   WHERE organization_id=? AND user_id=? AND status='approved'
                     AND date(start_date)<=date(?) AND date(end_date)>=date(?)""",
                (ctx.organization_id, m["id"], deadline, deadline),
            ).fetchone()
        else:
            approved_leave = conn.execute(
                "SELECT COUNT(*) AS c FROM leave_requests WHERE organization_id=? AND user_id=? AND status='approved' AND date(end_date)>=date('now')",
                (ctx.organization_id, m["id"]),
            ).fetchone()
        skills = [r["name"] for r in conn.execute(
            """SELECT s.name FROM employee_profiles ep
               JOIN employee_skills es ON es.employee_profile_id=ep.id
               JOIN skills s ON s.id=es.skill_id
               WHERE ep.organization_id=? AND ep.user_id=?""",
            (ctx.organization_id, m["id"]),
        ).fetchall()]
        candidates.append({
            "user_id": m["id"], "name": m["name"], "role": m["role"], "skills": skills,
            "open_tasks": open_tasks["c"], "workload_hours": float(open_tasks["hrs"] or 0),
            "approved_leave": approved_leave["c"] > 0,
            "presence_status": m["presence_status"] or "offline",
            "work_hours_start": m["work_hours_start"], "work_hours_end": m["work_hours_end"], "timezone": m["timezone"] or "UTC",
        })
    return dict(task), candidates


@router.post("/recommend")
def recommend(payload: RecommendRequest, ctx: AuthContext = Depends(require_min_role("team_leader"))):
    conn = get_conn()
    try:
        policy = conn.execute(
            "SELECT mode, auto_assign_enabled FROM ai_policies WHERE organization_id=?",
            (ctx.organization_id,),
        ).fetchone()
        policy_mode = policy["mode"] if policy else "recommendation"
        auto_enabled = bool(policy["auto_assign_enabled"]) if policy else False
        if policy_mode == "off":
            raise HTTPException(status_code=409, detail="AI assignment is disabled")
        if payload.mode == "automatic" and (policy_mode != "automatic" or not auto_enabled):
            raise HTTPException(status_code=403, detail="Automatic assignment is not enabled by organization policy")
        task, candidates = _load_task_and_candidates(conn, ctx, payload.task_id)
        prompt = _build_prompt(task, candidates)
        try:
            ai = chat_completion(prompt, response_format={"type": "json_object"})
            parsed = _safe_json(ai["content"])
        except AIServiceError as e:
            raise HTTPException(status_code=502, detail=str(e))

        allowed_ids = {c["user_id"] for c in candidates}
        rec_id = parsed.get("recommended_user_id")
        needs_review = bool(parsed.get("needs_human_review", False))
        explanation = str(parsed.get("explanation") or "")
        if rec_id is not None and rec_id not in allowed_ids:
            rec_id = None
            needs_review = True
            explanation = (explanation + " Invalid recommendation was rejected.").strip()
        if rec_id is not None:
            cand = next((c for c in candidates if c["user_id"] == rec_id), None)
            if not cand or cand["approved_leave"]:
                rec_id = None
                needs_review = True
                explanation = (explanation + " Candidate unavailable due to leave/constraints.").strip()
            elif not cand["work_hours_start"] or not cand["work_hours_end"]:
                rec_id = None
                needs_review = True
                explanation = (explanation + " Candidate missing working-hours constraints.").strip()

        status = "suggested"
        applied = False
        if payload.mode == "automatic" and rec_id is not None and not needs_review and ctx.role in ("owner", "admin"):
            conn.execute("UPDATE tasks SET assignee_user_id=?, updated_at=CURRENT_TIMESTAMP WHERE id=? AND organization_id=?", (rec_id, task["id"], ctx.organization_id))
            conn.execute("INSERT INTO task_updates (organization_id,task_id,actor_user_id,old_status,new_status,note) VALUES (?,?,?,?,?,?)",
                         (ctx.organization_id, task["id"], ctx.user_id, task["status"], task["status"], f"AI auto-assigned to user {rec_id}"))
            status = "applied"
            applied = True
        elif payload.mode == "automatic":
            needs_review = True

        cur = conn.execute(
            """INSERT INTO ai_recommendations (organization_id,task_id,requested_by_user_id,mode,input_snapshot_json,output_json,explanation,status)
               VALUES (?,?,?,?,?,?,?,?)""",
            (ctx.organization_id, task["id"], ctx.user_id, payload.mode, json.dumps({"task": task, "candidates": candidates}),
             json.dumps(parsed), explanation, status),
        )
        recommendation_id = cur.lastrowid
        conn.execute(
            "INSERT INTO audit_events (organization_id,actor_user_id,action,entity_type,entity_id,details_json) VALUES (?,?,?,?,?,?)",
            (ctx.organization_id, ctx.user_id, "ai.recommend", "task", str(task["id"]), json.dumps({"recommended_user_id": rec_id, "applied": applied, "needs_human_review": needs_review})),
        )
        conn.commit()
        return {
            "recommendation_id": recommendation_id,
            "task_id": task["id"],
            "recommended_user_id": rec_id,
            "explanation": explanation,
            "confidence": parsed.get("confidence"),
            "needs_human_review": needs_review,
            "applied": applied,
            "candidates": parsed.get("candidates", []),
        }
    finally:
        conn.close()


@router.post("/chat")
def chat(payload: ChatRequest, ctx: AuthContext = Depends(get_org_context)):
    conn = get_conn()
    try:
        scope = visible_user_ids(conn, ctx)
        task_where = "organization_id=?"
        task_args: list = [ctx.organization_id]
        if ctx.role == "employee":
            task_where += " AND assignee_user_id=?"
            task_args.append(ctx.user_id)
        elif scope is not None:
            marks = ",".join("?" * len(scope))
            task_where += f" AND (assignee_user_id IN ({marks}) OR assignee_user_id IS NULL)"
            task_args.extend(scope)
        tasks = [dict(r) for r in conn.execute(
            f"SELECT id,title,status,priority,deadline,assignee_user_id,effort_hours,required_skills_json FROM tasks WHERE {task_where} ORDER BY id DESC LIMIT 20",
            task_args,
        ).fetchall()]
        members: list[dict] = []
        if ctx.role != "employee":
            member_where = "m.organization_id=?"
            member_args: list = [ctx.organization_id]
            if scope is not None:
                marks = ",".join("?" * len(scope))
                member_where += f" AND u.id IN ({marks})"
                member_args.extend(scope)
            members = [dict(r) for r in conn.execute(
                f"SELECT u.id,u.name,m.role FROM memberships m JOIN users u ON u.id=m.user_id WHERE {member_where} ORDER BY u.name LIMIT 100",
                member_args,
            ).fetchall()]
        leave_where = "organization_id=?"
        leave_args: list = [ctx.organization_id]
        if scope is not None:
            marks = ",".join("?" * len(scope))
            leave_where += f" AND user_id IN ({marks})"
            leave_args.extend(scope)
        leave = [dict(r) for r in conn.execute(
            f"SELECT user_id,start_date,end_date,status FROM leave_requests WHERE {leave_where} ORDER BY id DESC LIMIT 20",
            leave_args,
        ).fetchall()]
        context = {"tasks": tasks, "members": members, "leave": leave, "current_user_role": ctx.role}
        if payload.task_id:
            task, candidates = _load_task_and_candidates(conn, ctx, payload.task_id)
            context["selected_task"] = task
            context["candidates"] = candidates
        system = (
            "You are an assistant for a workforce management app. Answer using only the provided organization context. "
            "If asked to assign work, do not claim assignment was made; instead recommend using the AI recommendation flow. "
            "Be concise and practical.\n"
            f"Organization context:\n{json.dumps(context)}"
        )
        history = [
            {"role": r["role"], "content": r["content"]}
            for r in conn.execute(
                """SELECT role, content FROM chat_messages
                   WHERE organization_id=? AND user_id=? ORDER BY id DESC LIMIT 12""",
                (ctx.organization_id, ctx.user_id),
            ).fetchall()[::-1]
        ]
        messages = [{"role": "system", "content": system}, *history, {"role": "user", "content": payload.message}]
        try:
            ai = chat_completion(messages, timeout=30.0)
        except AIServiceError as e:
            raise HTTPException(status_code=502, detail=str(e))
        reply = str(ai["content"]).strip()
        conn.execute(
            "INSERT INTO chat_messages (organization_id, user_id, role, content) VALUES (?, ?, 'user', ?)",
            (ctx.organization_id, ctx.user_id, payload.message),
        )
        conn.execute(
            "INSERT INTO chat_messages (organization_id, user_id, role, content) VALUES (?, ?, 'assistant', ?)",
            (ctx.organization_id, ctx.user_id, reply),
        )
        conn.execute(
            "INSERT INTO audit_events (organization_id, actor_user_id, action, entity_type, entity_id, details_json) VALUES (?,?,?,?,?,?)",
            (ctx.organization_id, ctx.user_id, "ai.chat", "chat", None, json.dumps({"task_id": payload.task_id})),
        )
        conn.commit()
        return {"reply": reply}
    finally:
        conn.close()


@router.get("/chat/history")
def chat_history(ctx: AuthContext = Depends(get_org_context)):
    conn = get_conn()
    try:
        rows = conn.execute(
            """SELECT id, role, content, created_at FROM chat_messages
               WHERE organization_id=? AND user_id=? ORDER BY id DESC LIMIT 50""",
            (ctx.organization_id, ctx.user_id),
        ).fetchall()
        return [dict(r) for r in rows[::-1]]
    finally:
        conn.close()
