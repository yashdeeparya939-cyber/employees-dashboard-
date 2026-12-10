import json
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..auth import AuthContext, get_current_context, require_min_role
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
    if content.startswith("```"):
        content = content.strip("`")
        if content.lower().startswith("json"):
            content = content[4:].strip()
    try:
        return json.loads(content)
    except Exception as e:
        raise AIServiceError("AI returned invalid JSON") from e


def _load_task_and_candidates(conn, org_id: int, task_id: int):
    task = conn.execute("SELECT * FROM tasks WHERE id=? AND organization_id=?", (task_id, org_id)).fetchone()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    members = conn.execute(
        """SELECT u.id, u.name, m.role, p.work_hours_start, p.work_hours_end, p.timezone, p.presence_status
           FROM memberships m JOIN users u ON u.id=m.user_id
           LEFT JOIN employee_profiles p ON p.user_id=u.id AND p.organization_id=m.organization_id
           WHERE m.organization_id=?""",
        (org_id,),
    ).fetchall()
    candidates = []
    for m in members:
        open_tasks = conn.execute(
            "SELECT COUNT(*) as c, COALESCE(SUM(effort_hours),0) as hrs FROM tasks WHERE organization_id=? AND assignee_user_id=? AND status!='completed'",
            (org_id, m["id"]),
        ).fetchone()
        approved_leave = conn.execute(
            "SELECT COUNT(*) as c FROM leave_requests WHERE organization_id=? AND user_id=? AND status='approved' AND date(end_date)>=date('now')",
            (org_id, m["id"]),
        ).fetchone()
        skills = [r["name"] for r in conn.execute(
            """SELECT s.name FROM employee_profiles ep
               JOIN employee_skills es ON es.employee_profile_id=ep.id
               JOIN skills s ON s.id=es.skill_id
               WHERE ep.organization_id=? AND ep.user_id=?""",
            (org_id, m["id"]),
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
        task, candidates = _load_task_and_candidates(conn, ctx.organization_id, payload.task_id)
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

        conn.execute(
            """INSERT INTO ai_recommendations (organization_id,task_id,requested_by_user_id,mode,input_snapshot_json,output_json,explanation,status)
               VALUES (?,?,?,?,?,?,?,?)""",
            (ctx.organization_id, task["id"], ctx.user_id, payload.mode, json.dumps({"task": task, "candidates": candidates}),
             json.dumps(parsed), explanation, status),
        )
        conn.execute(
            "INSERT INTO audit_events (organization_id,actor_user_id,action,entity_type,entity_id,details_json) VALUES (?,?,?,?,?,?)",
            (ctx.organization_id, ctx.user_id, "ai.recommend", "task", str(task["id"]), json.dumps({"recommended_user_id": rec_id, "applied": applied, "needs_human_review": needs_review})),
        )
        conn.commit()
        return {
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
def chat(payload: ChatRequest, ctx: AuthContext = Depends(get_current_context)):
    conn = get_conn()
    try:
        tasks = [dict(r) for r in conn.execute(
            "SELECT id,title,status,priority,deadline,assignee_user_id,effort_hours,required_skills_json FROM tasks WHERE organization_id=? ORDER BY id DESC LIMIT 20",
            (ctx.organization_id,),
        ).fetchall()]
        members = [dict(r) for r in conn.execute(
            "SELECT u.id,u.name,m.role FROM memberships m JOIN users u ON u.id=m.user_id WHERE m.organization_id=? ORDER BY u.name",
            (ctx.organization_id,),
        ).fetchall()]
        leave = [dict(r) for r in conn.execute(
            "SELECT user_id,start_date,end_date,status FROM leave_requests WHERE organization_id=? ORDER BY id DESC LIMIT 20",
            (ctx.organization_id,),
        ).fetchall()]
        context = {"tasks": tasks, "members": members, "leave": leave, "current_user_role": ctx.role}
        if payload.task_id:
            task, candidates = _load_task_and_candidates(conn, ctx.organization_id, payload.task_id)
            context["selected_task"] = task
            context["candidates"] = candidates
        system = (
            "You are an assistant for a workforce management app. Answer using only the provided organization context. "
            "If asked to assign work, do not claim assignment was made; instead recommend using the AI recommendation flow. "
            "Be concise and practical."
        )
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": f"Context:\n{json.dumps(context)}\n\nUser question:\n{payload.message}"},
        ]
        try:
            ai = chat_completion(messages, timeout=30.0)
        except AIServiceError as e:
            raise HTTPException(status_code=502, detail=str(e))
        conn.execute(
            "INSERT INTO audit_events (organization_id,actor_user_id,action,entity_type,entity_id,details_json) VALUES (?,?,?,?,?,?)",
            (ctx.organization_id, ctx.user_id, "ai.chat", "chat", None, json.dumps({"task_id": payload.task_id})),
        )
        conn.commit()
        return {"reply": str(ai["content"]).strip()}
    finally:
        conn.close()
