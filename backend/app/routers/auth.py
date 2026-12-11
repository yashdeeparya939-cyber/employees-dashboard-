from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr, Field

from ..auth import AuthContext, get_current_context, require_min_role
from ..config import settings
from ..db import get_conn
from ..security import expires_in, hash_password, new_token, utc_now_iso, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    organization_name: str = Field(min_length=2, max_length=120)
    admin_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    timezone: str = Field(default="UTC", min_length=2, max_length=64)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class InviteRequest(BaseModel):
    email: EmailStr
    role: str = Field(pattern="^(admin|department_manager|team_leader|employee)$")


class AcceptInviteRequest(BaseModel):
    token: str
    name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=128)


def _session_payload(ctx: AuthContext) -> dict:
    return {
        "user": {"id": ctx.user_id, "email": ctx.email, "name": ctx.name},
        "organization_id": ctx.organization_id,
        "role": ctx.role,
    }


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        "session_token",
        token,
        httponly=True,
        samesite="lax",
        secure=settings.session_cookie_secure,
        path="/",
        max_age=60 * 60 * 24 * 7,
    )


@router.post("/register", status_code=201)
def register(payload: RegisterRequest, response: Response):
    conn = get_conn()
    try:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (payload.email.lower(),)).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="Email already registered")
        cur = conn.execute(
            "INSERT INTO organizations (name, timezone) VALUES (?, ?)",
            (payload.organization_name.strip(), payload.timezone),
        )
        org_id = cur.lastrowid
        cur = conn.execute(
            "INSERT INTO users (email, name, password_hash) VALUES (?, ?, ?)",
            (payload.email.lower(), payload.admin_name.strip(), hash_password(payload.password)),
        )
        user_id = cur.lastrowid
        conn.execute(
            "INSERT INTO memberships (organization_id, user_id, role) VALUES (?, ?, 'owner')",
            (org_id, user_id),
        )
        conn.execute(
            "INSERT INTO ai_policies (organization_id, mode, auto_assign_enabled, config_json) VALUES (?, 'recommendation', 0, '{}')",
            (org_id,),
        )
        token = new_token()
        conn.execute(
            "INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)",
            (token, user_id, expires_in()),
        )
        conn.execute(
            "INSERT INTO audit_events (organization_id, actor_user_id, action, entity_type, entity_id, details_json) VALUES (?,?,?,?,?,?)",
            (org_id, user_id, "auth.register", "organization", str(org_id), None),
        )
        conn.commit()
        _set_session_cookie(response, token)
        return {
            "user": {"id": user_id, "email": payload.email.lower(), "name": payload.admin_name.strip()},
            "organization": {"id": org_id, "name": payload.organization_name.strip()},
            "role": "owner",
        }
    finally:
        conn.close()


@router.post("/login")
def login(payload: LoginRequest, response: Response):
    conn = get_conn()
    try:
        user = conn.execute("SELECT * FROM users WHERE email = ?", (payload.email.lower(),)).fetchone()
        if not user or not verify_password(payload.password, user["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid email or password")
        membership = conn.execute(
            "SELECT organization_id, role FROM memberships WHERE user_id = ? ORDER BY id LIMIT 1",
            (user["id"],),
        ).fetchone()
        token = new_token()
        conn.execute(
            "INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)",
            (token, user["id"], expires_in()),
        )
        conn.commit()
        _set_session_cookie(response, token)
        return {
            "user": {"id": user["id"], "email": user["email"], "name": user["name"]},
            "organization_id": membership["organization_id"] if membership else None,
            "role": membership["role"] if membership else None,
        }
    finally:
        conn.close()


@router.post("/logout")
def logout(request: Request, response: Response):
    token = request.cookies.get("session_token")
    conn = get_conn()
    try:
        if token:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            conn.commit()
        response.delete_cookie("session_token", path="/")
        return {"ok": True}
    finally:
        conn.close()


@router.get("/me")
def me(ctx: AuthContext = Depends(get_current_context)):
    return _session_payload(ctx)


@router.post("/invitations", status_code=201)
def create_invitation(payload: InviteRequest, ctx: AuthContext = Depends(require_min_role("admin"))):
    conn = get_conn()
    try:
        token = new_token()
        cur = conn.execute(
            """
            INSERT INTO invitations (organization_id, email, role, token, invited_by, expires_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (ctx.organization_id, payload.email.lower(), payload.role, token, ctx.user_id, expires_in(168)),
        )
        conn.commit()
        return {
            "id": cur.lastrowid,
            "organization_id": ctx.organization_id,
            "email": payload.email.lower(),
            "role": payload.role,
            "token": token,
        }
    finally:
        conn.close()


@router.post("/invitations/accept")
def accept_invitation(payload: AcceptInviteRequest, response: Response):
    conn = get_conn()
    try:
        invite = conn.execute(
            "SELECT * FROM invitations WHERE token = ? AND accepted_at IS NULL",
            (payload.token,),
        ).fetchone()
        if not invite:
            raise HTTPException(status_code=404, detail="Invitation not found or already used")
        if invite["expires_at"] and invite["expires_at"] <= utc_now_iso():
            raise HTTPException(status_code=410, detail="Invitation has expired")
        user = conn.execute("SELECT * FROM users WHERE email = ?", (invite["email"],)).fetchone()
        if user:
            user_id = user["id"]
        else:
            cur = conn.execute(
                "INSERT INTO users (email, name, password_hash) VALUES (?, ?, ?)",
                (invite["email"], payload.name.strip(), hash_password(payload.password)),
            )
            user_id = cur.lastrowid
        conn.execute(
            """
            INSERT INTO memberships (organization_id, user_id, role)
            VALUES (?, ?, ?)
            ON CONFLICT(organization_id, user_id) DO UPDATE SET role=excluded.role
            """,
            (invite["organization_id"], user_id, invite["role"]),
        )
        conn.execute("UPDATE invitations SET accepted_at = CURRENT_TIMESTAMP WHERE id = ?", (invite["id"],))
        token = new_token()
        conn.execute(
            "INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)",
            (token, user_id, expires_in()),
        )
        conn.commit()
        _set_session_cookie(response, token)
        return {
            "ok": True,
            "organization_id": invite["organization_id"],
            "role": invite["role"],
            "email": invite["email"],
        }
    finally:
        conn.close()
