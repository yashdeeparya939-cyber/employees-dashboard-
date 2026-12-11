# Test Strategy

## Principles

- Every plan checklist item is marked complete only after its tests pass.
- Prefer small unit tests for core logic, integration tests for APIs/DB, and Playwright (or equivalent) E2E for key journeys.
- No fixed dummy credentials shipped; test accounts only in dev/test fixtures.

## Per-phase acceptance & tests

### Part 1 - Planning and Codebase Review
- Tests: verify documented structure/requirements against repository.
- Success: user approves plan; current code and next steps documented.
- Gate: no implementation before approval.

### Part 2 - Infrastructure and Backend Scaffolding
- Tests: container builds; start/stop scripts run on supported platforms; `/` serves sample page; `/health` (or example API) responds.
- Success: one documented local command starts app; frontend and backend reachable.

### Part 3 - Frontend Foundation
- Tests: frontend unit/component tests; accessibility checks (labels, keyboard, focus, contrast basics); production static build succeeds.
- Success: static frontend displays workforce dashboard and core navigation without backend dependency.

### Part 4 - Authentication and Organization Access
- Tests: auth (sign-in/out), invitation flow, role-permission matrix, session expiry/invalid session, cross-tenant isolation (user in org A cannot read/write org B).
- Success: users access only permitted org data/actions.

### Part 5 - Database Design
- Tests: validate `docs/database-schema.json`; migration/init tests; constraints/FKs; tenant scoping; idempotent init (no overwrite of existing data).
- Success: user approves schema; DB initializes reliably.
- Gate: wait for schema approval.

### Part 6 - Backend APIs and Business Logic
- Tests: backend unit tests (availability calc, permission checks, validators); API integration tests; authorization and tenant-isolation tests; DB persistence tests.
- Success: core workforce operations work via documented APIs with persistent data.

### Part 7 - Frontend and Backend Integration
- Tests: E2E (Playwright) for key role workflows (owner setup/invite, manager task assign, employee task/leave); persistence across reload/restart; error/expired-session handling.
- Success: persistent platform, not demo-only.

### Part 8 - OpenRouter AI Connectivity
- Tests: mocked unit tests for request/response/error/timeout handling; optional live connectivity check when valid key configured (simple arithmetic prompt); assert no secrets in logs.
- Success: backend calls `openai/gpt-oss-120b` and handles success/timeout/invalid key/provider errors.

### Part 9 - AI Workforce Allocation
- Tests: structured-output schema validation; assignment-rule tests (skills/hours/workload/deadlines/approved leave); invalid-ID/stale-data rejection; permission tests; mocked AI failure/uncertainty paths; audit record assertions.
- Success: recommendations explainable/validated; only authorized, approved/policy-permitted changes applied; model output never writes DB directly.

### Part 10 - AI Chat Sidebar and Live UI Updates
- Tests: chat UI component tests; API integration; structured response rendering; approval flow; automatic refresh; authorization scoping; failure-state E2E.
- Success: users discuss workforce ops with AI; only valid authorized changes reflected.

### Final Acceptance
- Docker build/start works per docs; frontend+backend run together.
- Auth/roles/invitations/tenant isolation verified.
- Core workflows persist (employees, hierarchy, tasks, leave, availability).
- AI recommendation and policy-controlled automatic assignment work safely.
- Automated tests pass; known limitations documented.
- `docs/` and root/`frontend/AGENTS.md` match actual implementation.

## Tooling

- Backend: `pytest` + FastAPI TestClient - `cd backend && python -m pytest` (20 tests).
- Frontend: Vitest + React Testing Library - `cd frontend && npm run test` (7 tests).
- Frontend typecheck: `npx tsc --noEmit`. Static build: `npm run build`.
- Playwright E2E: `cd frontend && npm run test:e2e` (2 tests). Starts its own backend on port 8010 with `backend/e2e.db` (`DATABASE_URL` override); uses system Chromium download from `playwright install chromium`. Non-reserved email domains required (`EmailStr` rejects `.test`).
- Lint: `next lint` not yet configured (prompts for ESLint setup on first run); no backend linter configured.
