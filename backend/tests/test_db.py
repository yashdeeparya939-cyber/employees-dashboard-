import sqlite3

from app.db import get_conn, init_db
from app.config import settings


def test_init_db_idempotent(tmp_path):
    db = tmp_path / "t.db"
    old = settings.database_url
    settings.database_url = f"sqlite:///{db}"
    try:
        init_db()
        init_db()
        conn = get_conn()
        try:
            tables = {r["name"] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            assert "organizations" in tables
            assert "memberships" in tables
            assert "tasks" in tables
            assert "audit_events" in tables
            versions = [r["version"] for r in conn.execute("SELECT version FROM schema_version ORDER BY version").fetchall()]
            assert versions == [1, 2, 3]
            cols = {r["name"] for r in conn.execute("PRAGMA table_info(org_units)").fetchall()}
            assert "manager_user_id" in cols
            tables = {r["name"] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            assert "chat_messages" in tables
        finally:
            conn.close()
    finally:
        settings.database_url = old


def test_tenant_scoping_and_constraints(tmp_path):
    db = tmp_path / "t2.db"
    old = settings.database_url
    settings.database_url = f"sqlite:///{db}"
    try:
        init_db()
        conn = get_conn()
        try:
            conn.execute("INSERT INTO organizations (name) VALUES ('A')")
            conn.execute("INSERT INTO organizations (name) VALUES ('B')")
            conn.execute("INSERT INTO users (email,name,password_hash) VALUES ('a@x.com','A','h')")
            conn.execute("INSERT INTO users (email,name,password_hash) VALUES ('b@x.com','B','h')")
            conn.execute("INSERT INTO memberships (organization_id,user_id,role) VALUES (1,1,'owner')")
            conn.execute("INSERT INTO memberships (organization_id,user_id,role) VALUES (2,2,'owner')")
            conn.commit()
            rows = conn.execute("SELECT user_id FROM memberships WHERE organization_id=1").fetchall()
            assert [r["user_id"] for r in rows] == [1]
            try:
                conn.execute("INSERT INTO memberships (organization_id,user_id,role) VALUES (1,1,'owner')")
                conn.commit()
                assert False, "expected unique constraint"
            except sqlite3.IntegrityError:
                pass
        finally:
            conn.close()
    finally:
        settings.database_url = old
