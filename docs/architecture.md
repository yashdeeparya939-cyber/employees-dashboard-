# Architecture

## Status

Parts 1-6 and 8-10 implemented and tested (see `docs/PLAN.md`). Final Acceptance: E2E passing; Docker verification and user approval remain.

## Repository layout

- `frontend/` - Next.js (TypeScript) app. Static export built and served at `/` by FastAPI.
- `backend/` - FastAPI app (Python). Owns API, auth, DB access, AI integration.
- `scripts/` - Start/stop scripts for macOS, Windows, Linux.
- `docs/` - Planning and implementation docs (`PLAN.md`, this file, test strategy, schema, code review).
- `Dockerfile` at root - packages app for local run.
- `.env` (local only, gitignored) / `.env.example` (names only, committed).

## Current state

- Frontend, backend, migrations, scripts, and Docker config exist and are wired together.
- SQLite database auto-created from `backend/migrations` (versions tracked in `schema_version`).
- Decision: frontend was built from scratch (prior "existing MVP" references were stale).

## API boundaries

- Backend (FastAPI) is the only authority for auth, permissions, tenant scoping, data mutation, and AI calls.
- Frontend calls backend JSON APIs; no direct DB or OpenRouter access from browser.
- FastAPI serves the built static Next.js app at `/` and exposes `/api/*` (and `/health`).
- AI calls go through a backend service layer (`openai/gpt-oss-120b` via OpenRouter, key from `OPENROUTER_API_KEY`).

## Data ownership & tenancy

- SQLite local DB (auto-created when missing). Single source of truth.
- Every organization-owned record carries `organization_id` (tenant scope). Every protected query filters by tenant and verifies role permissions server-side.
- Core areas: organizations, users, memberships/roles, org units, employee profiles/skills, schedules, presence, tasks/task updates/assignments, leave requests, AI assignment policies/recommendations/audit events.
- Data access isolated behind a repository/service layer to allow future DB migration.
- Schema saved as `docs/database-schema.json`; approved and implemented in `backend/migrations` (Part 5 gate passed).

## Core workflows (MVP)

1. Org owner creates account/org; onboarding (details, structure, units, invites, AI prefs).
2. Invited employees join; roles enforced server-side (Owner, Admin, Dept Manager, Team Leader, Employee).
3. Managers create/assign/prioritize/track tasks; employees update own task progress.
4. Availability computed from schedules + workload + task duration/deadlines + approved leave (presence != capacity; pending leave != approved).
5. Leave request/approve/reject; approved leave affects availability and AI.
6. AI recommendation mode (suggest + human confirm) and policy-controlled automatic mode; validated structured JSON; never auto-write from model output.

## Risks & mitigations

- **Stale plan assumptions (frontend exists):** resolved by decision to scaffold fresh; docs updated.
- **Tenant leakage:** enforce org scoping + role checks on every server operation; integration tests for cross-tenant access.
- **AI unsafe actions:** backend-only calls, structured output validation against current DB/permissions, human review on uncertainty, audit log; model output never writes DB directly.
- **Secret exposure:** `.env` gitignored; `.env.example` names only; no secrets in logs/client.
- **Scope creep:** follow MVP scope and phase gates; no unrelated features.

## Open questions (resolve during implementation)

- Session mechanism (cookie-based server session vs JWT) - pick simplest secure option in Part 4.
- Exact org-unit type taxonomy beyond default Org > Departments > Teams > Employees (keep configurable).
- Whether to use Next.js static export (`output: 'export'`) or a build copied into backend static dir (decide in Part 2/3 based on routing needs).
- Seed data shape for local dev/test accounts (dev-only, documented).
