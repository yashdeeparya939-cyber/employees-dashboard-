# AGENTS.md

# AI-Powered Workforce Management Platform

## Business Requirements

### Product Overview

Build a modern, user-friendly, AI-powered workforce management platform as a multi-tenant web application. Organizations use the platform to structure their workforce, manage employees, assign and track tasks, understand availability, and manage leave.

The product must be easy for employees to use, provide managers with useful team oversight, and help organizations make better task-assignment decisions with AI.

### Account Creation and Onboarding

- The product is organization-first. A new customer account is created by an organization owner or an authorized administrator.
- Employees join an existing organization through an invitation or an administrator-controlled enrollment process.
- Do not provide an independent personal-workspace account flow in the initial product.
- Guide the organization owner through a simple onboarding process:
  1. Create the organization account.
  2. Enter the organization's basic details.
  3. Set up or customize the organization structure.
  4. Add departments, teams, or other organizational units.
  5. Invite employees and assign roles.
  6. Configure AI task-assignment preferences.
  7. Open the organization dashboard.
- Keep onboarding progressive. Ask only for information needed at each step and explain each step in plain language.

### Organization Structure

- Support a flexible hierarchy rather than hard-coding a fixed structure.
- Provide this sensible default structure: Organization → Departments → Teams → Employees.
- Allow authorized administrators to create, rename, move, and manage organizational units.
- Support custom unit types where needed, such as divisions, departments, teams, or project groups.
- Support parent-child relationships between organizational units.
- Make the hierarchy easy to understand through navigation, tree views, and breadcrumbs.
- Prevent invalid hierarchy changes and preserve correct access permissions when employees or units are moved.

### Roles and Permissions

Support role-based access with appropriate permissions for:

- **Organization Owner:** Full control of the organization, billing or subscription settings if included, organization structure, users, and policies.
- **Organization Admin:** Organization configuration, employee management, and operational settings permitted by the owner.
- **Department Manager:** Management of the departments and teams assigned to them.
- **Team Leader:** Management of their team's tasks and day-to-day workload.
- **Employee:** Access to their own profile, assigned tasks, schedule, availability, and leave requests.

Enforce permissions on the server. Hiding a button in the frontend is not sufficient authorization. Users must not access another organization's data unless they have an explicit membership and permission.

### Employee Management

- Allow authorized users to invite employees, assign roles, and add employees to organizational units.
- Provide an employee profile with relevant work information, such as name, work email, job title, skills, team, working hours, and time zone.
- Show task workload, schedule, and availability to authorized managers.
- Restrict private employee information and leave details to authorized viewers.
- Allow an employee to view and update permitted parts of their own profile.
- Support searching and filtering employees by permitted attributes such as name, role, department, team, and availability.

### Task Management

- Allow authorized managers to create, assign, edit, prioritize, and track tasks.
- A task should support a title, description, required skills, estimated duration or effort, priority, deadline, status, creator, and assignee.
- Employees should have a personal task view showing task details, priority, due date, and progress.
- Employees should be able to update task progress and status according to the workflow.
- Managers should be able to view task progress across the organizational units they manage.
- Provide clear task states such as Assigned, In Progress, Blocked, and Completed. Keep the workflow understandable and consistent.
- Record important task changes with timestamps and the responsible user or system.

### AI Task Assignment

Support both AI recommendation and automatic assignment modes.

- **Recommendation Mode:** AI evaluates suitable employees and recommends one or more candidates. An authorized manager reviews and confirms the assignment.
- **Automatic Mode:** If an authorized organization administrator enables it, AI may assign eligible tasks automatically within configured rules and limits.
- Allow organizations to configure the assignment mode and, where appropriate, apply different modes to selected task types or organizational units.
- Consider employee skills, working hours, current workload, task duration, deadlines, priority, approved leave, and existing commitments.
- Explain why an employee is recommended or why an automatic assignment was made.
- If information is missing, conflicting, or uncertain, send the decision for human review.
- Never assign a task during approved leave or outside the organization's configured working constraints.
- Online status alone must not be treated as proof that an employee has capacity.
- AI must follow the same organization boundaries and role permissions as human users.
- Keep an audit record of AI recommendations, automatic assignments, relevant factors, timestamps, and subsequent human changes.

### Availability and Workload

Keep these concepts distinct:

- **Presence:** Whether an employee is currently online or offline.
- **Work status:** Whether the employee is available, busy, or otherwise occupied.
- **Schedule availability:** Whether the employee has enough working capacity during the requested task period.
- **Leave:** Whether leave is pending, approved, or rejected.

Requirements:

- Provide a calendar or schedule view that helps managers understand employee capacity over time.
- Calculate availability using working hours, existing assigned work, estimated task duration, and approved leave.
- Show employees as Available, Busy, Offline, or On Leave where appropriate, with clear text labels as well as visual indicators.
- Do not interpret offline presence as automatically unavailable for future scheduled work.
- Do not count pending leave as approved leave. Make pending requests visible to authorized reviewers.
- Highlight scheduling conflicts and overloaded employees.

### Leave Management

- Employees can submit leave requests with the required dates and any organization-required information.
- Authorized managers can approve or reject requests.
- Employees can see the status of their own requests.
- Approved leave must update schedule availability and AI assignment decisions.
- Keep leave reasons private and visible only to authorized people.

### Dashboards and User Experience

- Provide separate, role-appropriate views for organization owners/admins, managers, team leaders, and employees.
- The manager dashboard should summarize tasks, team workload, availability, pending leave requests, and AI recommendations.
- The employee dashboard should prioritize assigned tasks, deadlines, schedule, progress updates, and leave requests.
- Use a polished, professional, responsive interface for desktop, tablet, and mobile.
- Make common actions easy to find and complete.
- Include useful loading, empty, error, and success states.
- Use clear labels, helpful guidance, and confirmation for important actions.
- Do not overwhelm employees with organization-wide administrative information.

### MVP Scope

Prioritize a complete and reliable first release with:

1. Organization account creation and authentication.
2. Organization onboarding and flexible hierarchy management.
3. Employee invitations, profiles, and role-based access.
4. Task creation, assignment, and progress tracking.
5. Employee presence and schedule-based availability.
6. Leave requests and approvals.
7. AI recommendation mode and policy-controlled automatic assignment.
8. Role-specific dashboards.
9. Persistent data storage, audit records, and essential tests.

Do not add unrelated features until these core workflows are complete and tested.

## Scalability Across Organization Sizes

The product must support organizations ranging from small teams to large, multi-location enterprises through one configurable platform. Do not build separate applications for different organization sizes. Keep the core workflows consistent and let organization settings, permissions, enabled capabilities, and usage limits adapt the experience.

### Organization Profiles

Support different operating needs without imposing rigid employee-count assumptions:

- **Small organizations and startups:** Keep setup lightweight. Make it easy to create a simple structure, invite a small team, assign tasks, and see availability without requiring complex administration.
- **Medium-sized organizations:** Support multiple departments and teams, delegated managers, workload views, leave approvals, and configurable AI assignment policies.
- **Large organizations:** Support deeper or customized hierarchies, multiple offices or locations, delegated administration, granular permissions, consolidated reporting, and organization-wide policies.
- **Enterprise organizations:** Provide a foundation for advanced security controls, auditability, integrations, custom workflows, and centralized administration. Add enterprise-specific capabilities only when they are required and scoped.

These are experience profiles, not fixed employee-count categories. Do not hard-code organization size thresholds into business logic.

### Configurable Product Behavior

- Keep one shared product and codebase for all organization sizes.
- Allow authorized administrators to configure hierarchy, roles, working schedules, leave policies, task workflows, AI assignment modes, and organizational settings.
- Use sensible defaults so small organizations can start quickly, while allowing larger organizations to configure more detailed structures and controls.
- Support multiple locations and time zones where required. Store timestamps consistently and display them in the relevant user's or organization's time zone.
- Design permissions for delegation: large organizations should not require every manager to have organization-wide access.
- Make organization-level settings explicit and predictable. Avoid hidden behavior based only on employee count.
- If subscription plans are introduced, keep plan entitlements and usage limits in configuration or billing logic rather than scattering plan checks throughout UI components and business logic.
- Do not make essential security, privacy, or data-isolation protections optional or dependent on subscription tier.

### Scalability and Performance

- Scope every organization-owned record and query to its tenant. Never rely only on frontend filtering for tenant isolation.
- Use pagination, filtering, and server-side querying for large employee, task, and organizational-unit lists.
- Avoid loading an entire organization's workforce or task history into the browser when only a subset is needed.
- Design indexes around common organization-scoped lookups, such as employees by unit, tasks by assignee/status/deadline, and leave by employee/date/status.
- Use asynchronous jobs for lengthy operations such as bulk invitations, notifications, imports, reports, and AI assignment batches.
- Keep dashboards responsive by loading summaries first and fetching detailed data as needed.
- Add caching only where correctness and tenant isolation can be maintained. Cache keys must include the relevant organization and permission context.
- Test core workflows with realistic data volumes, including organizations with many units, employees, and concurrent tasks.
- Prefer modular services and clear boundaries, but avoid premature microservices or infrastructure complexity. Start with a well-structured application and scale components when evidence requires it.

### Consistent Experience at Every Size

- Small organizations should not see unnecessary enterprise controls by default.
- Large organizations should be able to navigate complex structures without overwhelming employees with administrative detail.
- Keep employee experiences focused on their own tasks, schedule, availability, and leave.
- Keep manager experiences focused on the teams and units they are authorized to manage.
- Keep owner and administrator experiences focused on organization-wide configuration, access, policies, and reporting.
- Maintain the same design system and interaction patterns throughout the product.

### Acceptance Criteria

- A small organization can complete onboarding and assign its first task without configuring unnecessary advanced settings.
- An organization can add departments, teams, custom units, and locations without changing application code.
- Managers can administer only the organizational scope granted to them.
- Large lists and dashboards use efficient server-side data access and remain usable on smaller screens.
- Organization data remains isolated regardless of size, plan, role, or enabled capabilities.
- AI assignment follows the organization's configured policies and does not bypass permissions or workload constraints.

## Technical Decisions

- Frontend: Next.js with TypeScript, located in `frontend/`.
- Backend: Python FastAPI. Serve the built static Next.js app at `/` through FastAPI.
- Package the application in Docker.
- Manage Python dependencies with `uv` inside the container.
- Use OpenRouter for AI requests with model `openai/gpt-oss-120b`.
- Read `OPENROUTER_API_KEY` from the project-root `.env`; never expose or commit it.
- Use a local SQLite database. Create the database if it does not exist.
- Provide start and stop scripts in `scripts/` for macOS, Windows, and Linux.
- Keep the backend, frontend, and AI integration modular and testable.

## Current State

- Parts 1-6 and 8-10 of `docs/PLAN.md` are complete with passing tests (backend 20, frontend 7, Playwright E2E 2).
- Next.js frontend in `frontend/` (static export served by FastAPI), FastAPI backend in `backend/`, SQLite via versioned migrations, scripts in `scripts/`.
- Remaining work: Final Acceptance — Docker build verification (Docker unavailable on the dev machine) and user MVP approval.
- Implementation follows `docs/PLAN.md` phase by phase, with approval gates respected. See `docs/code-review.md` for the latest review and resolutions.

## Working Documentation

- Store project planning and execution documents in `docs/`.
- Read `docs/PLAN.md` before starting or continuing implementation.
- Keep plans, decisions, and progress documentation current and concise.

## Technical Details

- Keep organization data isolated and enforce role permissions on the server.
- Use secure authentication, organization membership, and invitation flows.
- Validate frontend forms and backend requests consistently.
- Include database migrations or a clear schema initialization process, plus local seed data.
- Persist application data; do not use browser-only state or dummy data as the production store.
- Keep secrets on the server and out of source control.
- Add unit tests for core logic and integration/end-to-end tests for key user journeys. Use Playwright or an equivalent browser-testing tool.
- Include concise setup, environment, database, run, and test instructions in the README.
- Follow established repository conventions where they do not conflict with these explicit technical decisions.

### Suggested Core Data Areas

- Organizations, users, memberships, roles, and permissions.
- Organizational units, employee profiles, skills, and invitations.
- Tasks, task updates, schedules, presence, and availability.
- Leave requests, AI assignment policies, recommendations, and audit events.

Every organization-owned record must be scoped to its organization and checked on every relevant server operation.

## Strategy

1. Write plan with success criteria for each phase to be checked off. Include project scaffolding, including `.gitignore`, and rigorous unit testing.
2. Execute the plan ensuring all criteria are met.
3. Carry out extensive integration testing with Playwright or similar, fixing defects.
4. Only complete when the MVP is finished and tested, with the server running and ready for the user.

## Coding Standards

1. Use latest versions of libraries and idiomatic approaches as of today.
2. Keep it simple - NEVER over-engineer, ALWAYS simplify, NO unnecessary defensive programming. No extra features - focus on simplicity.
3. Be concise. Keep README minimal. IMPORTANT: no emojis ever.

## Product Style Blueprint

Create an original visual identity for this workforce management product. The reference screenshots define the structure of this instruction document only. Do not copy their example project's visual design, palette, or product requirements.

### Overall Visual Direction
- Use a modern, calm, professional SaaS style for daily business use.
- Prioritize clarity, scanability, and ease of use over decoration.
- Make the product feel trustworthy and approachable.
- Use a light interface by default, with neutral backgrounds and clear contrast.
- Keep visual patterns consistent across organization setup, manager dashboards, and employee dashboards.
- Avoid clutter, excessive gradients, unnecessary animation, and oversized decoration.

### Color System
- Define a cohesive original palette using design tokens; do not inherit colors from the reference screenshots.
- Use a restrained brand color for navigation and key brand moments.
- Use a clear action color for primary buttons, links, and selected states.
- Use secondary accents sparingly.
- Use neutral surface colors for backgrounds, cards, borders, and dividers.
- Use semantic colors consistently for success, warning, error, and informational states.
- Meet accessible contrast requirements and never communicate status through color alone.

### Typography
- Use a clean, readable sans-serif typeface.
- Establish a consistent type scale for page titles, section headings, card titles, body text, labels, and helper text.
- Use comfortable body text sizes and consistent line heights.
- Establish hierarchy through font weight and spacing rather than too many font sizes.

### Layout and Navigation
- Use a clear application shell with persistent primary navigation on desktop and responsive navigation on smaller screens.
- Keep the current organization and user context visible where relevant.
- Use breadcrumbs or a hierarchy navigator when moving through organization units.
- Give each page one clear primary purpose and make its main action easy to find.
- Use consistent content widths, spacing, and alignment.

### Cards, Tables, and Data Views
- Use cards to group related summaries and actions, not to wrap every small element.
- Prefer subtle borders and restrained shadows.
- Use readable tables for employee and task information, with clear row actions.
- Provide loading, empty, and error states for important data views.
- Make status, priority, deadline, and workload easy to scan.
- Make dense data usable on mobile through responsive layouts.

### Forms and Onboarding
- Keep forms short and divide longer setup into clear steps.
- Label every field and provide concise helper text when useful.
- Show validation messages beside the relevant field.
- Preserve entered values when validation fails.
- Explain important choices, especially organization structure and AI assignment settings.
- Confirm consequential actions such as invitations, leave decisions, and task assignments.

### Buttons and Interaction States
- Use consistent primary, secondary, tertiary, and destructive action styles.
- Use clear action labels such as "Create organization", "Invite employee", and "Assign task".
- Provide visible hover, focus, pressed, disabled, and loading states.
- Prevent accidental duplicate submissions.
- Confirm destructive or consequential actions.
- Ensure keyboard navigation and visible focus indicators.

### Role-Specific Experience
- **Organization owner/admin:** Focus on organization setup, people, permissions, policies, and operations.
- **Manager/team leader:** Focus on team capacity, task assignment, deadlines, leave requests, and progress.
- **Employee:** Focus on personal tasks, priorities, schedule, progress updates, and leave requests.
- Keep a consistent design language while showing each role only the navigation and actions allowed by its permissions.

### Responsive and Accessible Design
- Design mobile, tablet, and desktop layouts intentionally.
- Use semantic HTML and accessible component patterns.
- Ensure controls have labels and work with a keyboard.
- Respect reduced-motion preferences.
- Maintain readable contrast and sensible touch target sizes.
- Test key workflows at narrow and wide viewport sizes.

### Design System Implementation
- Create reusable tokens for colors, typography, spacing, radii, shadows, and breakpoints.
- Build shared components for buttons, inputs, dialogs, badges, navigation, cards, tables, and status indicators.
- Keep component variants consistent and avoid unnecessary one-off styling.
- Document design decisions briefly.
- Make the interface polished without adding complexity that does not improve usability.

## Instruction Writing
- Keep all agent instructions short, specific, and unambiguous.
- Use direct action verbs and avoid repetition, filler, and vague wording.
- State each requirement once in the most relevant section.
- Prefer concise bullets and clear acceptance criteria.
- Do not remove essential product, security, privacy, or quality requirements for brevity.
