from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..auth import AuthContext, get_org_context, require_min_role, visible_user_ids
from ..db import get_conn

router = APIRouter(prefix="/api/org", tags=["org"])


class OrgUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    timezone: str = Field(min_length=2, max_length=64)


class AIPolicyUpdate(BaseModel):
    mode: str = Field(pattern="^(off|recommendation|automatic)$")
    auto_assign_enabled: bool = False
    config: dict = Field(default_factory=dict)


@router.get("/current")
def current_org(ctx: AuthContext = Depends(get_org_context)):
    conn = get_conn()
    try:
        org = conn.execute(
            "SELECT id, name, timezone, created_at FROM organizations WHERE id = ?",
            (ctx.organization_id,),
        ).fetchone()
        if not org:
            raise HTTPException(status_code=404, detail="Organization not found")
        return dict(org)
    finally:
        conn.close()


@router.get("/members")
def members(limit: int = 500, offset: int = 0, ctx: AuthContext = Depends(require_min_role("team_leader"))):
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
        rows = conn.execute(
            f"""
            SELECT u.id, u.name, u.email, m.role
            FROM memberships m JOIN users u ON u.id = m.user_id
            WHERE {where}
            ORDER BY u.name LIMIT ? OFFSET ?
            """,
            [*args, limit, offset],
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@router.patch("/current")
def update_org(payload: OrgUpdate, ctx: AuthContext = Depends(require_min_role("admin"))):
    conn = get_conn()
    try:
        conn.execute(
            "UPDATE organizations SET name = ?, timezone = ? WHERE id = ?",
            (payload.name.strip(), payload.timezone, ctx.organization_id),
        )
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@router.get("/ai-policy")
def get_ai_policy(ctx: AuthContext = Depends(require_min_role("admin"))):
    conn = get_conn()
    try:
        import json
        row = conn.execute(
            "SELECT mode, auto_assign_enabled, config_json FROM ai_policies WHERE organization_id=?",
            (ctx.organization_id,),
        ).fetchone()
        if not row:
            conn.execute(
                "INSERT INTO ai_policies (organization_id, mode, auto_assign_enabled, config_json) VALUES (?, 'recommendation', 0, '{}')",
                (ctx.organization_id,),
            )
            conn.commit()
            row = conn.execute(
                "SELECT mode, auto_assign_enabled, config_json FROM ai_policies WHERE organization_id=?",
                (ctx.organization_id,),
            ).fetchone()
        return {
            "mode": row["mode"],
            "auto_assign_enabled": bool(row["auto_assign_enabled"]),
            "config": json.loads(row["config_json"] or "{}"),
        }
    finally:
        conn.close()


@router.patch("/ai-policy")
def update_ai_policy(payload: AIPolicyUpdate, ctx: AuthContext = Depends(require_min_role("admin"))):
    if payload.mode == "automatic" and not payload.auto_assign_enabled:
        raise HTTPException(status_code=400, detail="Automatic mode requires auto_assign_enabled")
    if payload.mode != "automatic":
        payload.auto_assign_enabled = False
    conn = get_conn()
    try:
        import json
        conn.execute(
            """
            INSERT INTO ai_policies (organization_id, mode, auto_assign_enabled, config_json)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(organization_id) DO UPDATE SET
                mode=excluded.mode,
                auto_assign_enabled=excluded.auto_assign_enabled,
                config_json=excluded.config_json,
                updated_at=CURRENT_TIMESTAMP
            """,
            (ctx.organization_id, payload.mode, int(payload.auto_assign_enabled), json.dumps(payload.config)),
        )
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()
