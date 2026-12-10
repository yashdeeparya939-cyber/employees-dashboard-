from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..auth import AuthContext, get_current_context, require_min_role
from ..db import get_conn

router = APIRouter(prefix="/api/org", tags=["org"])


class OrgUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    timezone: str = Field(min_length=2, max_length=64)


@router.get("/current")
def current_org(ctx: AuthContext = Depends(get_current_context)):
    if not ctx.organization_id:
        raise HTTPException(status_code=404, detail="No organization membership")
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
def members(ctx: AuthContext = Depends(require_min_role("team_leader"))):
    conn = get_conn()
    try:
        rows = conn.execute(
            """
            SELECT u.id, u.name, u.email, m.role
            FROM memberships m JOIN users u ON u.id = m.user_id
            WHERE m.organization_id = ?
            ORDER BY u.name
            """,
            (ctx.organization_id,),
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
