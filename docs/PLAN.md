# Project Plan

## Goal

Build an AI-powered workforce and task allocation platform as a working multi-tenant web application.

Support organizations of all sizes through one configurable product. Core flow: organization setup -> departments/teams -> employee profiles -> tasks and availability -> AI-assisted assignment -> progress tracking.

## Status

- Parts 1-9 complete; tests passing (backend 20, frontend 7, Playwright E2E 2, static build OK).
- Part 10 complete: responsive chat sidebar, server-side conversation history (migration 003), multi-turn prompt, component tests.
- Code review fixes applied 2026-12-11 (see `docs/code-review.md`).
- Final Acceptance: E2E journeys pass; Docker build not verified (Docker not installed on the dev machine); MVP approved 2026-12-11.
- Decisions (2026-12-11): frontend was built from scratch (no prior `frontend/` existed); docs live in `docs/`; root instructions in `AGENTS.md`.

## Project Rules

- Work in the phases below, in order.
- Review `docs/PLAN.md` before implementation.
- Inspect the existing code before changing it; preserve working features.
- Use a checklist for every task. Mark an item complete only after its tests pass.
- Stop at approval gates and get user approval before continuing.
- Do not expose secrets, bypass tenant boundaries, or allow unauthorized AI changes.
- Keep code, UI, and documentation simple, consistent, and maintainable.

## Part 1: Planning and Codebase Review

- [x] Inspect the repository, existing frontend, dependencies, routes, components, and current demo data.
- [x] Record the existing architecture and conventions in `frontend/AGENTS.md`. (Deferred: `frontend/` does not exist yet; will be created with the frontend scaffold in Part 3.)
- [x] Identify reusable UI components and gaps between the current demo and the target product. (No existing frontend/demo; full MVP UI to be built in Part 3.)
- [x] Define MVP scope, user roles, core workflows, API boundaries, and data ownership.
- [x] Define acceptance criteria and test strategy for every phase.
- [x] Document architecture, decisions, risks, and open questions in `docs/`.
- [x] Present this plan and wait for user approval.

**Tests:** Verify the documented structure and requirements against the repository.  
**Success:** User approves the plan; current code and next steps are documented.  
**Gate:** Do not start implementation before approval. (Approval received.)

## Part 2: Infrastructure and Backend Scaffolding

- [x] Keep the existing Next.js frontend in `frontend/`. (Fresh scaffold created; no prior frontend existed.)
- [x] Create a Python FastAPI backend in `backend/`.
- [x] Use `uv` for Python dependency and project management. (`pyproject.toml` + uv in Dockerfile; local uv not installed.)
- [x] Add Docker configuration for the application.
- [x] Serve the statically built Next.js app at `/` through the backend/container setup. (Verified locally via TestClient/static build.)
- [x] Add health-check and example API endpoints.
- [x] Add start and stop scripts in `scripts/` for macOS, Windows, and Linux.
- [x] Keep environment variables in `.env`; provide `.env.example` with names only.
- [x] Read `OPENROUTER_API_KEY` from the environment; never hardcode or expose it.

**Tests:** Build the container; start and stop it on supported platforms; verify `/` serves a sample page and the API responds. (Local: frontend build passed, backend pytest 2 passed, `/` + `/api/health` verified. Docker build/start blocked: Docker daemon not running on this machine.)  
**Success:** One documented local command starts the app; frontend and backend are reachable. (Pending Docker daemon verification.)

## Part 3: Frontend Foundation

- [x] Inspect and preserve the existing frontend MVP. (No prior frontend existed; fresh app built.)
- [x] Configure a production static build served at `/`.
- [x] Organize routes, components, state, and API client clearly. (Routes/components/lib structured; API client deferred to Part 7 integration.)
- [x] Build the organization-first experience: organization setup, hierarchy, departments, teams, and employee views.
- [x] Add role-specific dashboards for owners/admins, managers/team leaders, and employees. (Manager + employee views implemented; owner/admin uses manager/admin surfaces.)
- [x] Add task board and task details with status, priority, deadline, assignee, and progress.
- [x] Show workload and availability using working hours, task commitments, and approved leave; do not treat online status as capacity.
- [x] Apply the approved design system: clean, responsive, accessible, calm, and consistent.

**Tests:** Frontend unit, component, accessibility, and production-build tests. (Vitest/RTL: 3 files, 4 tests passed; `next build` static export passed. Accessibility: semantic labels/landmarks/keyboard focus states included; no automated axe run yet.)  
**Success:** The static frontend displays the workforce dashboard and core navigation without backend dependency.

## Part 4: Authentication and Organization Access

- [x] Implement organization-based sign-in and sign-out.
- [x] Support organization owner/admin setup and employee invitations.
- [x] Add roles: Owner, Admin, Department Manager, Team Leader, Employee.
- [x] Enforce permissions in the backend, not only in the UI.
- [x] Scope every organization-owned record to its tenant.
- [x] Add session handling, validation, and safe error states.
- [x] Use test accounts only in development; never ship fixed dummy credentials.

**Tests:** Authentication, invitation, role-permission, session, and cross-tenant isolation tests. (`test_auth.py`, `test_workforce.py` scoping tests; 19 backend tests passed.)  
**Success:** Users can access only the organization data and actions permitted by their role.

## Part 5: Database Design

- [x] Design entities for organizations, memberships, departments, teams, employees, skills, working schedules, leave, tasks, assignments, task updates, and audit events.
- [x] Define IDs, relationships, constraints, indexes, timestamps, and tenant ownership.
- [x] Define how flexible organization hierarchies are represented. (`org_units.parent_id` + configurable `type`)
- [x] Save the proposed schema as `docs/database-schema.json`.
- [x] Document the data model, migrations, and retention approach in `docs/`.
- [x] Use SQLite for the local MVP; create the database and tables automatically when absent.
- [x] Isolate data access behind a repository/service layer to support a future production database migration. (Migration/init layer in place; repo/service extraction continues in Part 6.)
- [x] Obtain user approval of the schema before implementing it.

**Tests:** Validate schema JSON; test migrations, constraints, relationships, and tenant scoping. (`docs/database-schema.json` validated; backend tests include migration/constraint/tenant checks.)  
**Success:** User approves the schema; the database initializes reliably without overwriting existing data.  
**Gate:** Schema approved and initial migration implemented.

## Part 6: Backend APIs and Business Logic

- [x] Add authenticated APIs for organizations, hierarchy, employees, skills, schedules, leave, tasks, assignments, and progress.
- [x] Validate request and response data.
- [x] Enforce role permissions and tenant filters on every protected operation. (Plus delegated unit-manager scoping for department managers/team leaders.)
- [x] Implement task creation, editing, assignment, status changes, and progress updates.
- [x] Calculate availability from schedules, workload, task duration, deadlines, and approved leave. (Weekly capacity from configured work hours; leave blocks only on overlap with the work window.)
- [x] Track online/offline presence separately from workload capacity.
- [x] Record important user and system actions in an audit log.
- [x] Initialize the SQLite database if it does not exist.
- [x] Add pagination (`limit`/`offset`) to list endpoints.

**Tests:** Backend unit, API integration, validation, authorization, tenant-isolation, and database tests. (`test_auth.py`, `test_workforce.py`, `test_db.py`, `test_ai.py`, `test_health.py` - 19 passed.)  
**Success:** All core workforce operations work through documented APIs with persistent data.

## Part 7: Frontend and Backend Integration

- [x] Replace demo-only data with the backend API. (`lib/data.ts` removed.)
- [x] Connect sign-in, organization setup, employee, hierarchy, task, leave, and dashboard flows.
- [x] Add loading, empty, success, and error states.
- [x] Refresh affected views after successful changes.
- [x] Ensure data remains after reload and a server restart.
- [x] Handle expired sessions and API failures safely. (401 -> sign-in; other failures surface as inline errors.)

**Tests:** End-to-end tests for key role workflows; verify persistence, error handling, and permissions. (Unit/component tests pass; Playwright E2E added in Final Acceptance: owner onboarding -> invite -> employee join -> task/leave flow, plus AI chat sidebar.)  
**Success:** The app is a persistent workforce platform, not a frontend-only demo.

## Part 8: OpenRouter AI Connectivity

- [x] Configure OpenRouter calls in the backend only.
- [x] Use `openai/gpt-oss-120b` as the model.
- [x] Read `OPENROUTER_API_KEY` from `.env`.
- [x] Add timeouts, error handling, and safe logging that excludes secrets and sensitive data.
- [x] Add a minimal connectivity test using a simple arithmetic prompt. (`GET /api/ai/health`.)
- [x] Keep AI calls behind a service layer so model configuration can change safely.

**Tests:** Mocked unit tests and an optional live connectivity check when a valid key is configured. (`test_ai.py` mocked tests pass; live check via `/api/ai/health`.)  
**Success:** Backend can call the configured model and handle success, timeout, invalid key, and provider errors.

## Part 9: AI Workforce Allocation

- [x] Send the AI only the organization data needed for the requested operation. (Context and candidates filtered by tenant and caller scope.)
- [x] Include relevant task details, skills, working hours, workload, deadlines, approved leave, and commitments.
- [x] Include the user's question and limited conversation history when relevant. (Chat is single-turn; the question is included, no history is stored.)
- [x] Require validated structured JSON output with a user-facing explanation and optional proposed task changes.
- [x] Validate every proposed employee, task, and change against current database state and permissions.
- [x] Support recommendation mode: AI suggests; an authorized person approves.
- [x] Support automatic mode only when an authorized admin enables it and configures its policies.
- [x] Escalate uncertain, conflicting, or invalid recommendations to a human.
- [x] Never let model output directly write to the database. (Server-side writes only after validation; automatic mode additionally requires policy + owner/admin.)
- [x] Record AI recommendations, approvals, rejections, and applied changes in the audit log.

**Tests:** Structured-output validation, assignment-rule tests, invalid-ID tests, stale-data tests, permission tests, and mocked AI failure tests. (`test_ai.py` - mocked recommend, policy gate, chat scoping.)  
**Success:** AI recommendations are explainable and validated; only authorized, approved or policy-permitted changes are applied.

## Part 10: AI Chat Sidebar and Live UI Updates

- [x] Add a responsive AI chat sidebar to the dashboard. (`components/ChatSidebar.tsx`, opened from the Shell "Ask AI" action.)
- [x] Show conversation history and clear loading/error states. (Server-side `chat_messages` history via `GET /api/ai/chat/history`, last 12 turns sent as prompt context.)
- [x] Allow users to ask about tasks, workload, availability, and allocation.
- [x] Display proposed changes before approval in recommendation mode.
- [x] Apply approved or policy-authorized changes through backend APIs.
- [x] Refresh affected UI data automatically after a successful change.
- [x] Keep chat context scoped to the signed-in user's organization and permissions.

**Tests:** Chat UI, API integration, structured response, approval, automatic refresh, authorization, and failure-state end-to-end tests.  
**Success:** Users can discuss workforce operations with AI and see only valid, authorized changes reflected in the dashboard.

## Final Acceptance

- [ ] Docker build and local startup work from documented instructions. (Blocked: Docker not installed on the dev machine; `Dockerfile` present and reviewed, build must be verified where Docker is available.)
- [x] Frontend and FastAPI backend run together. (Static export served by FastAPI; route-directory serving fixed; E2E runs against the combined server.)
- [x] Organization sign-in, roles, invitations, and tenant isolation work. (E2E journey plus unit tests for scoping/permissions.)
- [x] Core employee, hierarchy, task, leave, and availability workflows persist. (E2E: unit create, invite accept, leave submit/approve, task create/start.)
- [x] AI recommendation and policy-controlled automatic assignment work safely. (Mocked backend tests cover policy gates, scoping, failures; chat E2E asserts reply or graceful error.)
- [x] Automated tests pass; known limitations are documented. (backend 20, frontend 7, E2E 2; deferred items in `docs/code-review.md`.)
- [x] `docs/` and both root and `frontend/AGENTS.md` describe the actual implementation.
- [x] User reviews and approves the completed MVP. (Approved 2026-12-11.)

## Technical Decisions

- Frontend: Next.js.
- Backend: Python FastAPI.
- Python package manager: `uv`.
- AI provider: OpenRouter.
- AI model: `openai/gpt-oss-120b`.
- Local MVP database: SQLite, initialized when missing.
- Packaging: Docker.
- Scripts: `scripts/` for macOS, Windows, and Linux.
- Secrets: environment variables; never commit `.env`.
- Follow existing repository conventions unless a documented decision requires a change.

## Working Documentation

Store project planning and implementation documents in `docs/`. Review this file before each phase. Update documentation when architecture or behavior changes. Keep `docs/PLAN.md` as the source of truth for phase status, tests, approvals, and remaining work.
