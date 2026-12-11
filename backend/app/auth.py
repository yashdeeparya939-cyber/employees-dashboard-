from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException, Request, status

from .db import get_conn
from .security import utc_now_iso


@dataclass
class AuthContext:
    user_id: int
    email: str
    name: str
    organization_id: int | None
    role: str | None


ROLE_ORDER = {
    "employee": 1,
    "team_leader": 2,
    "department_manager": 3,
    "admin": 4,
    "owner": 5,
}


def _extract_token(request: Request, authorization: str | None) -> str | None:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization.split(" ", 1)[1].strip()
    cookie = request.cookies.get("session_token")
    return cookie or None


def get_current_context(
    request: Request,
    authorization: str | None = Header(default=None),
) -> AuthContext:
    token = _extract_token(request, authorization)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    conn = get_conn()
    try:
        row = conn.execute(
            """
            SELECT s.token, s.expires_at, u.id as user_id, u.email, u.name
            FROM sessions s JOIN users u ON u.id = s.user_id
            WHERE s.token = ?
            """,
            (token,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session")
        if row["expires_at"] <= utc_now_iso():
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            conn.commit()
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired")
        membership = conn.execute(
            "SELECT organization_id, role FROM memberships WHERE user_id = ? ORDER BY id LIMIT 1",
            (row["user_id"],),
        ).fetchone()
        return AuthContext(
            user_id=row["user_id"],
            email=row["email"],
            name=row["name"],
            organization_id=membership["organization_id"] if membership else None,
            role=membership["role"] if membership else None,
        )
    finally:
        conn.close()


def require_role(*roles: str):
    def dep(ctx: AuthContext = Depends(get_current_context)) -> AuthContext:
        if ctx.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return ctx

    return dep


def require_min_role(min_role: str):
    def dep(ctx: AuthContext = Depends(get_current_context)) -> AuthContext:
        if not ctx.role or ROLE_ORDER.get(ctx.role, 0) < ROLE_ORDER[min_role]:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return ctx

    return dep


def get_org_context(ctx: AuthContext = Depends(get_current_context)) -> AuthContext:
    if not ctx.organization_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No organization membership")
    return ctx


def visible_user_ids(conn, ctx: AuthContext) -> set[int] | None:
    """User ids the context may manage. None means unrestricted (owner/admin).

    Managers (department_manager/team_leader) are scoped to users whose profile
    sits in a unit they manage, including child units. A manager who manages no
    unit only sees their own data. Employees always resolve to themselves.
    """
    if ctx.role in ("owner", "admin"):
        return None
    roots = [
        r["id"]
        for r in conn.execute(
            "SELECT id FROM org_units WHERE organization_id=? AND manager_user_id=?",
            (ctx.organization_id, ctx.user_id),
        ).fetchall()
    ]
    units: set[int] = set(roots)
    frontier = list(roots)
    while frontier:
        marks = ",".join("?" * len(frontier))
        children = [
            r["id"]
            for r in conn.execute(
                f"SELECT id FROM org_units WHERE organization_id=? AND parent_id IN ({marks})",
                [ctx.organization_id, *frontier],
            ).fetchall()
        ]
        frontier = [c for c in children if c not in units]
        units.update(frontier)
    if not units:
        return {ctx.user_id}
    marks = ",".join("?" * len(units))
    rows = conn.execute(
        f"SELECT user_id FROM employee_profiles WHERE organization_id=? AND org_unit_id IN ({marks})",
        [ctx.organization_id, *units],
    ).fetchall()
    return {r["user_id"] for r in rows} | {ctx.user_id}
