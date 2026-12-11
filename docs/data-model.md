# Data Model

## Scope

MVP schema (Part 5), approved and implemented in `backend/migrations`.

## Tenancy and access

- `organizations` is the tenant boundary.
- `users` are global identities; `memberships` connect users to orgs with role (`owner`, `admin`, `department_manager`, `team_leader`, `employee`).
- All org-owned rows include `organization_id`. Every query/mutation must filter by `organization_id` and enforce role/permission checks server-side.
- `sessions` stores server-side session tokens (HttpOnly cookie holds token).

## Core entities

- **Org structure:** `org_units` (`parent_id` nullable) supports Org > Departments > Teams and custom unit types. `manager_user_id` names the manager of a unit; department managers and team leaders are scoped to users in the units they manage (including child units).
- **People:** `employee_profiles` (1 per user per org) holds title, unit, work email, timezone, work hours, presence. `skills` + `employee_skills` normalize skills.
- **Tasks:** `tasks` hold assignment/work metadata; `task_updates` records status/progress changes.
- **Leave:** `leave_requests` with `pending/approved/rejected`; approved leave affects availability/AI. Only pending requests can be decided.
- **AI:** `ai_policies` stores org mode/config; `ai_recommendations` stores input snapshot, structured output, explanation, status.
- **Audit:** `audit_events` records important user/system/AI actions.

## Availability model

- `presence_status` = online/offline only (not capacity).
- Capacity/availability is computed from configured weekly work hours (profile `work_hours_start`/`work_hours_end`, default 40h), assigned task effort, and approved leave.
- Pending leave is visible but not treated as approved.
- Leave blocks assignment only when it overlaps the work window from today to the task deadline.

## Migration / initialization

- SQLite file auto-created when missing.
- Forward-only SQL migrations in `backend/migrations` tracked by `schema_version`.
- Init on startup applies pending migrations; never drops existing data.

## Indexing (MVP)

- Tenant lookup indexes on all org-owned tables (`organization_id`).
- Common filters: members by org/role; units by org/parent; tasks by org/assignee/status/deadline; leave by org/user/status/date; audit/recommendations by org/entity/time.
