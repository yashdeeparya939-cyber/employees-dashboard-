# Code Review

Reviewed: 2026-12-11. Scope: full repository (backend, frontend, scripts, docs).

## Resolutions (2026-12-11)

All High and Medium findings fixed; selected Low findings fixed. Verified by 19 backend tests, 4 frontend tests, and a passing static build.

| # | Finding | Resolution |
|---|---------|------------|
| 1 | Path traversal in static handler | Fixed: `main.py` resolves the target and requires containment under `frontend/out`; traversal attempts fall back to `index.html`. Covered by `test_path_traversal_cannot_read_env`. |
| 2 | AI chat leaked org-wide data to employees | Fixed: `ai.py` chat context now uses the same role/scope filters as the REST endpoints (employees get only their own tasks/leave, no member list). Covered by `test_chat_context_is_role_scoped`. |
| 3 | Plan status out of sync | Fixed: `docs/PLAN.md` status and checkboxes updated to match the code. |
| 4 | Leave guard bypass via task PATCH | Fixed: shared `_validate_assignee` used by create, assign, and PATCH (leave check only when the assignee changes). |
| 5 | No delegated scope for managers | Fixed: migration `002_unit_managers.sql` adds `org_units.manager_user_id`; `visible_user_ids` scopes tasks, leave, members, availability, task access, assignment targets, and AI candidates to managed units (incl. children). Managers with no managed unit see only their own data. Admin sets the manager via `PATCH /api/units/{id}` and the unit tree select on the setup page. Covered by `test_manager_sees_only_managed_unit_scope`. |
| 6 | Leave re-decision allowed | Fixed: decisions only allowed while `status='pending'` (409 otherwise). Covered by `test_leave_cannot_be_decided_twice`. |
| 7 | Availability ignored work hours; N+1 queries; no pagination | Fixed: weekly capacity derived from profile work hours (default 40h), availability batched into 3 queries, `limit`/`offset` added to tasks/units/members/leave. Covered by `test_availability_uses_configured_work_hours`. |
| 8 | Over-broad leave assignment block | Fixed: assignment blocked only when approved leave overlaps [today, task deadline]. Covered by `test_future_leave_allows_assignment_with_earlier_deadline`. |
| 9 | Null-membership guard missing | Fixed: `get_org_context` dependency raises 403 on org-scoped routes when the user has no organization. Profile `org_unit_id` validated against the tenant. |
| 10 | Unknown `/api/*` returned 200 | Fixed: returns 404. Covered by `test_unknown_api_path_returns_404`. |
| 11 | `useAuth` stale deps / error masking | Fixed: `ApiRequestError` carries HTTP status; redirect to sign-in only on 401; roles serialized for stable effect deps; `Shell` shows an error card instead of redirecting on non-401 failures. |
| 12 | Dead code | Fixed: `frontend/lib/data.ts` removed; redundant role check in task status update removed. |
| 13 | Naive JSON fence stripping | Fixed: regex-based fence handling in `_safe_json`. |
| 14 | Plaintext session tokens / no cleanup | Deferred: documented limitation for the MVP; revisit before production. |
| 15 | Dev-only cookie/CORS defaults; no AI rate limiting | Deferred: must be flipped/disabled for HTTPS deployment; noted as a production task. |
| 16 | Invitation delivery is response-only | Deferred: acceptable for MVP (token shown to the inviting admin); email delivery is out of scope. |

## Test Results

- Backend: `pytest` - 19 passed.
- Frontend: `vitest` - 4 passed (3 files); `next build` static export passed.
- Docker build/start: not verified (Docker daemon unavailable); still open per `docs/PLAN.md`.

## Project Phase (from docs/PLAN.md, post-sync)

- Complete: Parts 1-6 and 8-9; Part 7 checklist done (Playwright E2E still pending).
- Remaining: Final Acceptance (Docker verification blocked - Docker not installed on the dev machine; user MVP review pending).
- Next gate: user approval before starting the remaining work.

## Strengths

- Consistent tenant scoping: every query filters by `organization_id`.
- Server-side authorization via `require_min_role` / `ROLE_ORDER`; UI hiding is not the only gate.
- Audit log written for auth, task, leave, profile, and AI actions (`workforce.py`, `auth.py`, `ai.py`).
- Solid security basics: PBKDF2-SHA256 with 200k iterations, constant-time compare, `httponly` session cookie, tokens generated with `secrets`.
- AI output is validated against current DB state (valid member, no approved leave, working hours present) before any write; automatic mode requires policy + owner/admin (`ai.py:110-160`).
- Migration runner with `schema_version` tracking; indexes cover common org-scoped lookups.
- Clean layout: `routers/`, `services/`, `tests/`, typed API client in `frontend/lib/api.ts`.

## Findings

### High

1. **Path traversal in static file handler** - `backend/app/main.py:59-68`.
   `target = static_dir / full_path` is used without resolving/verifying containment. A request such as `GET /..%2f..%2f.env` can serve the project-root `.env` (containing `OPENROUTER_API_KEY`).
   Fix: `resolved = target.resolve()` and require `resolved.is_relative_to(static_dir.resolve())` before `FileResponse`; otherwise fall back to `index.html` or 404.

2. **AI chat exposes org-wide data to employees** - `backend/app/routers/ai.py:188-207`.
   `/api/tasks` restricts employees to their own tasks, but `/api/ai/chat` injects all org tasks, members, and leave rows into the prompt for any authenticated role. An employee can extract other people's tasks and leave dates through chat.
   Fix: build chat context with the same role filters used by the REST endpoints (employee -> own tasks only; limit member/leave fields by role).

3. **Plan status out of sync with code** - `docs/PLAN.md:9-12`.
   Status says Part 1 only; Parts 4, 6, 8, 9 are implemented with passing tests but unchecked. This misleads phase tracking.
   Fix: verify each checklist item against code, check off what is done, and update the Status section.

### Medium

4. **Leave guard bypass via task PATCH** - `backend/app/routers/workforce.py:196-216` vs `149-168`.
   `POST /tasks/{id}/assign` blocks assignment during approved leave; `PATCH /tasks/{id}` accepts `assignee_user_id` with no leave check. Same rule, two paths, one enforced.
   Fix: extract a shared assignee-validation helper and call it from both endpoints.

5. **No delegated scope for managers** - `backend/app/auth.py:81-87`, workforce queries.
   `department_manager` and `team_leader` receive org-wide read/write on tasks, leave, and members. AGENTS.md requires managers to administer only their granted units.
   Fix (Part 6/7): resolve the user's managed `org_units` and add scope filters for manager roles.

6. **Leave decisions can be repeated** - `backend/app/routers/workforce.py:307-323`.
   No check on current status; an approved request can be flipped to rejected later, silently changing availability.
   Fix: allow decision only while `status == 'pending'`.

7. **Availability ignores configured work hours** - `backend/app/routers/workforce.py:353-361`.
   Capacity is hardcoded to 40h; `work_hours_start/end` are fetched but unused. Also 4 queries per member (N+1), and no endpoint uses pagination despite the scalability requirement.
   Fix: derive capacity from profile work hours; batch queries; add limit/offset to list endpoints.

8. **Over-broad leave block on assignment** - `backend/app/routers/workforce.py:163-168`.
   Any approved leave with `end_date >= today` blocks assignment entirely, even if the leave is months away and unrelated to the task period.
   Fix: block only when leave overlaps the task deadline/working period.

9. **Missing null-membership guard** - `backend/app/auth.py:57-67`, `backend/app/routers/workforce.py:71-78`.
   `organization_id` may be `None`; `GET /api/units` then queries with `NULL` and silently returns `[]`. Multi-org membership is resolved as `ORDER BY id LIMIT 1` with no user control.
   Fix: raise 403/404 when `organization_id is None` on org-scoped routes; document the single-org MVP limitation.

10. **Unknown `/api/*` paths return HTTP 200** - `backend/app/main.py:61-62`.
    The catch-all returns `{"detail": "Not Found"}` as a plain dict (status 200).
    Fix: `raise HTTPException(404)` or return `JSONResponse(status_code=404, ...)`.

### Low

11. **`useAuth` stale closure and error masking** - `frontend/lib/useAuth.tsx:13-27`.
    `allowedRoles` is missing from the dependency array; any network failure redirects to `/login`, hiding real errors from the user.
12. **Dead code** - `frontend/lib/data.ts` is no longer imported; redundant employee role check at `workforce.py:227-230` (subsumed by the next line).
13. **Naive JSON fence stripping** - `backend/app/routers/ai.py:51-59`: `strip("`")` removes all backticks, including ones inside content. Prefer `removeprefix("```json")`-style handling or a regex.
14. **Session hygiene** - tokens stored plaintext in `sessions`; expired rows are only deleted when touched. Consider hashing tokens at rest and periodic cleanup.
15. **Production configuration** - `session_cookie_secure=False` and localhost CORS (`main.py:21-27`) are dev-only defaults; must be flipped/disabled when deployed behind HTTPS. No rate limiting on AI endpoints (cost/abuse control).
16. **Invitation delivery** - the invite token is returned in the API response only; no email/link flow yet. Acceptable for MVP if documented.

## Deferred Items

- Session token hashing and expired-session cleanup (#14).
- Production configuration: secure cookie flag, CORS restriction, AI endpoint rate limiting (#15).
- Invitation email delivery (#16).
