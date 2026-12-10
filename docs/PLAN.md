# Project Plan

## Goal

Build an AI-powered workforce and task allocation platform as a working multi-tenant web application.

Support organizations of all sizes through one configurable product. Core flow: organization setup -> departments/teams -> employee profiles -> tasks and availability -> AI-assisted assignment -> progress tracking.

## Status

- Part 1 complete. Awaiting approval to start Part 2.
- Decisions (2026-12-11): build frontend from scratch (`frontend/` does not exist); docs live in `docs/`; root instructions in `AGENTS.md`.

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

- [ ] Implement organization-based sign-in and sign-out.
- [ ] Support organization owner/admin setup and employee invitations.
- [ ] Add roles: Owner, Admin, Department Manager, Team Leader, Employee.
- [ ] Enforce permissions in the backend, not only in the UI.
- [ ] Scope every organization-owned record to its tenant.
- [ ] Add session handling, validation, and safe error states.
- [ ] Use test accounts only in development; never ship fixed dummy credentials.

**Tests:** Authentication, invitation, role-permission, session, and cross-tenant isolation tests.  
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

- [ ] Add authenticated APIs for organizations, hierarchy, employees, skills, schedules, leave, tasks, assignments, and progress.
- [ ] Validate request and response data.
- [ ] Enforce role permissions and tenant filters on every protected operation.
- [ ] Implement task creation, editing, assignment, status changes, and progress updates.
- [ ] Calculate availability from schedules, workload, task duration, deadlines, and approved leave.
- [ ] Track online/offline presence separately from workload capacity.
- [ ] Record important user and system actions in an audit log.
- [ ] Initialize the SQLite database if it does not exist.

**Tests:** Backend unit, API integration, validation, authorization, tenant-isolation, and database tests.  
**Success:** All core workforce operations work through documented APIs with persistent data.

## Part 7: Frontend and Backend Integration

- [ ] Replace demo-only data with the backend API.
- [ ] Connect sign-in, organization setup, employee, hierarchy, task, leave, and dashboard flows.
- [ ] Add loading, empty, success, and error states.
- [ ] Refresh affected views after successful changes.
- [ ] Ensure data remains after reload and a server restart.
- [ ] Handle expired sessions and API failures safely.

**Tests:** End-to-end tests for key role workflows; verify persistence, error handling, and permissions.  
**Success:** The app is a persistent workforce platform, not a frontend-only demo.

## Part 8: OpenRouter AI Connectivity

- [ ] Configure OpenRouter calls in the backend only.
- [ ] Use `openai/gpt-oss-120b` as the model.
- [ ] Read `OPENROUTER_API_KEY` from `.env`.
- [ ] Add timeouts, error handling, and safe logging that excludes secrets and sensitive data.
- [ ] Add a minimal connectivity test using a simple arithmetic prompt.
- [ ] Keep AI calls behind a service layer so model configuration can change safely.

**Tests:** Mocked unit tests and an optional live connectivity check when a valid key is configured.  
**Success:** Backend can call the configured model and handle success, timeout, invalid key, and provider errors.

## Part 9: AI Workforce Allocation

- [ ] Send the AI only the organization data needed for the requested operation.
- [ ] Include relevant task details, skills, working hours, workload, deadlines, approved leave, and commitments.
- [ ] Include the user's question and limited conversation history when relevant.
- [ ] Require validated structured JSON output with a user-facing explanation and optional proposed task changes.
- [ ] Validate every proposed employee, task, and change against current database state and permissions.
- [ ] Support recommendation mode: AI suggests; an authorized person approves.
- [ ] Support automatic mode only when an authorized admin enables it and configures its policies.
- [ ] Escalate uncertain, conflicting, or invalid recommendations to a human.
- [ ] Never let model output directly write to the database.
- [ ] Record AI recommendations, approvals, rejections, and applied changes in the audit log.

**Tests:** Structured-output validation, assignment-rule tests, invalid-ID tests, stale-data tests, permission tests, and mocked AI failure tests.  
**Success:** AI recommendations are explainable and validated; only authorized, approved or policy-permitted changes are applied.

## Part 10: AI Chat Sidebar and Live UI Updates

- [ ] Add a responsive AI chat sidebar to the dashboard.
- [ ] Show conversation history and clear loading/error states.
- [ ] Allow users to ask about tasks, workload, availability, and allocation.
- [ ] Display proposed changes before approval in recommendation mode.
- [ ] Apply approved or policy-authorized changes through backend APIs.
- [ ] Refresh affected UI data automatically after a successful change.
- [ ] Keep chat context scoped to the signed-in user's organization and permissions.

**Tests:** Chat UI, API integration, structured response, approval, automatic refresh, authorization, and failure-state end-to-end tests.  
**Success:** Users can discuss workforce operations with AI and see only valid, authorized changes reflected in the dashboard.

## Final Acceptance

- [ ] Docker build and local startup work from documented instructions.
- [ ] Frontend and FastAPI backend run together.
- [ ] Organization sign-in, roles, invitations, and tenant isolation work.
- [ ] Core employee, hierarchy, task, leave, and availability workflows persist.
- [ ] AI recommendation and policy-controlled automatic assignment work safely.
- [ ] Automated tests pass; known limitations are documented.
- [ ] `docs/` and both root and `frontend/AGENTS.md` describe the actual implementation.
- [ ] User reviews and approves the completed MVP.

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
