# CRM Studio AI — session status

Updated: 19 December 2026

## Product direction

This is an **AI-first CRM with complete manual paths**. AI should help users find work, draft actions, and act only with permission and approval. Businesses must be able to use the CRM without a local model and connect their own hosted AI or other systems through APIs. The local prototype is not yet a complete commercial CRM.

## Where the project is

- Repository and local checkout: `D:\coding\crm1`, separate from the YouTube project.
- Local app: `http://127.0.0.1:18080/`; Django/DRF backend with PostgreSQL. A Windows scheduled task named `CRM Studio AI Local` launches local services. Ollama is optional for manual CRM work.
- Current interface: one server-rendered HTML/JavaScript workspace in `backend/templates/workspace.html`. The Next.js/React frontend described in the original proposal has not been built.
- See `git status` before branching, merging, or publishing. Local credentials and runtime files live under ignored `.venv/`; do not commit them.
- The initial pasted proposal is a scope reference. Later user direction takes precedence: AI-first, manual fallback, and easy external integration.

## Implemented in this development conversation

### Foundation and access

- Django project, PostgreSQL schema and migrations, health endpoints, local virtual environment, and local launcher.
- Tenant records and membership checks on CRM APIs. Admin and member roles, member management for existing users, and protection against removing the last admin.
- Browser sign-in and sign-out. The user-facing `kt` account and KT workspace were provisioned locally after the sign-in failure. Credentials are stored in ignored `.venv/kt-credentials.txt`.
- Removed the HTTP Basic challenge that caused the second native browser password popup.
- Added short-lived, revocable browser sessions. Password verification happens at sign-in; subsequent section requests use a session token. The token is kept in browser memory and revoked on sign-out.
- Tenant-bound integration tokens with read or write scope, expiry, hashed storage, and revocation. REST APIs provide a path for external/hosted AI and business integrations. Fine-grained permissions are still pending.

### Manual CRM

- Browser screens and REST endpoints for accounts, contacts, leads, opportunities, tasks, activities, support cases, products, campaigns, quotes, invoice drafts, workspace settings, members, custom fields, workflow rules, and integration tokens.
- Lead conversion to contact, optional account, and optional opportunity with transactional behavior.
- Overview metrics for sales and won revenue; CSV export with spreadsheet-formula escaping.
- Contact CSV preview/import with validation, tenant duplicate checks, batch limits, and idempotent commits.
- Contact consent events and campaign audience preview. Campaigns do not send messages.
- Product catalog, quotes with snapshotted lines/prices and status transitions, and a draft invoice from an accepted quote. Invoices are not issued or paid.
- Custom field definitions and validation for accounts, contacts, and leads.
- A simple rule that creates a task when a lead is created through the API.

### AI

- Local Ollama adapter using `qwen2.5:7b` for lead follow-up planning and aggregate workspace briefings.
- Follow-up proposals use bounded tenant lead data; the server validates proposed IDs and titles. A signed-in user approves task creation, and retries are idempotent.
- Manual task creation and all current record operations work without Ollama. Built-in hosted-model adapters are not implemented. Tenant-issued API tokens are the present integration route.

### Sign-in and navigation fixes from the latest work

- Diagnosed the failed `kt` login: the account did not exist. Created an active user with an admin workspace and verified authenticated tenant access.
- Diagnosed navigation lag: even empty sections took about **1.7–2.0 seconds** because HTTP Basic checked the password on every request.
- Added browser sessions and immediate section-heading updates. Local read-only navigation calls measured about **270–310 ms** after sign-in. Sign-in still takes about two seconds because it verifies the password once.
- A focused browser-session regression check passed (sign-in, tenant and product access, sign-out revocation, wrong-password response). These checks do not constitute a full project test or performance review.

### Daily-work UI slice (18 December 2026)

- Replaced raw UUID inputs with named account, contact, lead and opportunity selectors in the manual record forms. Relationship columns now display record names.
- Added record detail panels, search, sort and 20-row pagination to the record lists, plus a visible loading state and keyboard focus styling. Record lists now use server-side queries; relationship selectors still load complete option lists.
- Verified the embedded JavaScript with `node --check`, ran `manage.py check` with no issues, and rendered the workspace through Django's test client (HTTP 200 with the new controls present). Started the local services outside the sandbox; readiness and authenticated account, contact, lead, opportunity, task, case and activity endpoints responded successfully. Sandboxed localhost requests timed out, while the same endpoint responded outside the sandbox. Browser interaction with the new controls is still unverified; launcher reliability under the scheduled task remains to be investigated.
- The record lists now request server-side search, state filtering, sort, and one 20-row page at a time. The opt-in list-query API preserves the old array response for existing callers and applies tenant scoping before returning counts and results. Two new API behavior tests passed, as did the seven-test list-query and browser-session regression group. The JavaScript syntax and Django template render were checked again after integration. The local app was restarted with the new code; readiness returned HTTP 200 and an authenticated paged account request returned the expected response shape. Relationship selectors still load complete option lists, so they need a search-backed picker for large workspaces.
- Regression verification after the shared API change: 7 Django app tests passed; 9 standalone contract/policy tests passed and 1 CI-only PostgreSQL readiness test was skipped. `manage.py test` without explicit app labels discovers no tests in this layout, so the app and standalone groups must be run separately. No existing signed-in CRM browser tab was available for interaction testing.

### Bounded relationship pickers (19 December 2026)

- Relationship selectors now load a bounded first page and search the server as the user types. Existing linked records remain selected when editing, even when they fall outside the first page. Current list-page relationship labels are resolved through a bounded batch of IDs.
- Added the tenant-scoped `ids` list-query parameter (1–100 UUIDs) and documented it in `docs/core-api.md`. Invalid IDs return 400; cross-tenant IDs are excluded. The old array response without list-query parameters remains available.
- The focused test failed before the API change and passed afterward. The CRM app regression group passed 8 tests. JavaScript syntax and Django template rendering passed. After restarting the local app, readiness, the served picker template, the bounded list response, and invalid-ID rejection passed in a live local smoke check. Browser interaction is still unverified because no signed-in CRM tab was available.

### Customer-ready v1 journey started (19 December 2026)

- Plan: `docs/RELEASE_V1_PLAN.md`. A tenant admin can issue a one-time invitation for a member, list recent invitation statuses and revoke a pending invitation. A recipient can accept with a new username/password, or prove the password of an existing account with the invited email. Tokens are stored hashed, expire after 48 hours and cannot be replayed. The later identity slice replaced the original admin-copied link with email delivery.
- Members can change their password in Workspace settings after proving the current password. Django password validators apply and all browser sessions are revoked on success. Password recovery is still pending.
- The new `tenancy.0006_tenantinvitation` migration was applied to the local PostgreSQL database after a verified backup at `.venv/backups/before-invitations-20261219.dump`. The restarted app returned readiness OK, served the invitation UI and returned HTTP 200 for the admin invitation list. No live invitation was created during the smoke check.
- Lead conversion in the browser now presents account and optional opportunity choices before submission. The API's existing idempotency and cross-tenant account rejection passed two focused tests. The new UI passed JavaScript syntax and Django template rendering checks; a signed-in browser journey has not yet been exercised.
- The full CRM app group passed 14 tests after these changes; `makemigrations --check --dry-run` found no pending schema changes. The local app was restarted again after the conversion UI edit, returned readiness OK, and served both new browser flows. This is development verification, not a customer release gate.

### AI follow-up audit slice (21 December 2026)

- Added tenant-scoped, actor-visible history for follow-up plan creation, provider and model-output failures, approval, rejected apply and replay. The browser AI screen shows recent decisions. Audit entries contain fixed event and reason codes, proposal ID when available, and time; they omit raw prompts and model answers.
- Added migration `ai_assistant.0002_aiauditevent` and behavior tests for approval/replay, outage, changed lead and invalid model output. The full Django app group passed 20 tests; `makemigrations --check --dry-run` found no pending model changes, and workspace JavaScript syntax passed. This does not cover a signed-in browser journey.
- Windows reserved the former local PostgreSQL port 55439. The ignored local runtime and launcher now use port 55455. A verified backup was saved at `.venv/backups/before-ai-audit-20261221.dump` before applying the audit migration. After restart, the local workspace and database readiness returned HTTP 200 and the AI history UI was served.

### Identity and tenant boundaries in progress (21 December 2026)

- Invitations now send a one-time link to the requested email and return no bearer token to the admin. Password recovery uses one-hour emailed links with generic request responses, password validation, replay protection and browser-session revocation. A database-backed fixed-hour limiter covers sign-in, invitation acceptance, and recovery request/confirm. The ignored local runtime writes messages to `.venv/mail-outbox`; this is a development simulation and does not verify an external mailbox.
- Direct member addition by username is disabled. Product catalog, campaign and contact-consent writes now require a tenant admin. Operational sales records remain available to members. Focused role tests cover those denials, admin success, cross-tenant record access, and membership revocation. The current matrix and remaining review scope are in `docs/access-control.md`.
- Migration `tenancy.0007_passwordrecovery_securityratelimit` was applied locally after a verified backup at `.venv/backups/before-identity-20261221.dump`. The final CRM app group passed 31 tests; 9 standalone contract tests passed and 1 CI-only PostgreSQL test was skipped locally. `makemigrations --check --dry-run`, workspace JavaScript syntax and template rendering passed. The local file outbox delivered a test message, which was removed. After restart, workspace and database readiness returned HTTP 200. A signed-in browser journey remains unverified.
- Brevo SMTP is selected for a future public deployment; a verified sender, public HTTPS URL and credentials are not available yet. See `docs/email-delivery.md`. Synchronous mail and account-enumeration timing remain production release concerns.
- Basic credentials are now accepted only when obtaining a browser session; other routes require a session or tenant integration token. Django CSRF and frame-protection middleware are enabled. `manage.py check --deploy` still reports HTTPS-only settings (HSTS, SSL redirect and secure CSRF cookie), which must be configured with the eventual public TLS deployment.
- Additional focused integration-token tests passed for read-only scope, tenant binding, membership loss, revocation and denial on admin routes. The API returns 401 for invalid Bearer credentials and 403 for admin routes that do not accept Bearer authentication.

## What remains to be implemented

### Priority 1 — reliable, usable daily CRM

- Build a stronger frontend: responsive navigation, dedicated record detail pages, bulk actions, accessible forms, and clear loading/error states. Record lists and relationship selectors now use bounded server queries; browser interaction awaits verification.
- Finish authentication and account administration: real mailbox delivery and verification, durable email retries, further abuse controls, optional MFA/SSO, session management, and production-grade role and record permissions. Password recovery and email-backed invitations work in the local file-outbox simulation. Public self-signup is not present.
- Add owner/assignee fields, reminders, calendar and email/communication history, configurable pipelines and stage rules, forecasts, and richer dashboard/reporting.
- Finish data lifecycle: update/upsert imports, external IDs, deduplication/reconciliation, soft delete/restore, retention, and authorized purge.
- Resolve local launcher reliability and document a repeatable setup path. The earlier task was found stopped during debugging and restarted; the reason for that stop was not conclusively established.

### Priority 2 — broader AI-first product

- Expand the assistant from lead follow-up tasks to permission-aware tools across sales, support, marketing, and commerce, with clear previews and user approval for writes or external communication.
- Add hosted-model adapters and tenant-controlled provider configuration; ensure no tenant data is sent to an external provider without an explicit configuration and disclosure policy.
- Add drafts for personalized outreach, conversation summaries, recommendations, and evaluation/monitoring for model output. Sending email/WhatsApp/SMS remains unimplemented.
- Add an auditable history of AI proposals, approvals, actions, and failures; scheduling and background execution remain pending.

### Priority 3 — configurable commercial platform

- Custom entities, relationships, layouts, pipelines, dashboards, and industry templates. Current custom fields cover only three record types.
- General workflow builder with conditions, approval steps, durable jobs, retries, and notification actions. Current workflow handles only lead-created task rules.
- Support SLAs, escalation, knowledge base, customer portal, marketing segmentation/templates, campaign execution, orders, invoice issuing/taxes/payments, and document attachments.
- Webhooks, integration connectors/marketplace, OpenAPI reference, and narrower token scopes.
- White labeling beyond workspace name/color; domains/themes/logos, subscription/licensing and feature entitlements, SaaS provisioning, and dedicated-deployment tooling.

### Priority 4 — production readiness

- Replace the local development server with a deployable stack and implement background workers, storage, backups and restore drills, observability, rate limits, and incident procedures.
- Complete tenant isolation review, database row-level security where appropriate, security review, accessibility, load testing, migration and recovery checks, and end-to-end checks for critical journeys.
- Align README and API docs with the implemented code. Some planning text in `docs/core-api.md` and `README.md` still describes earlier or proposed states.
- Decide hosting, capacity targets, retention policy, and commercial terms before customer deployment.

## Recommended next build slice

1. Deliver and verify invitations through configured email, add account recovery and abuse controls, and review role permissions.
2. Complete dedicated lead and opportunity detail pages, ownership, linked work, and browser journey checks.
3. Extend the AI action framework around that journey, including approval and audit history.
4. Run staging deployment, restore, security, accessibility, and load gates before customer release.

The current 19 December onboarding and conversion slice passed 16 Django app tests, a no-pending-migrations check, workspace JavaScript syntax and template rendering, and a local HTTP smoke check. These checks do not establish production readiness.
The CI workflow explicitly runs the Django app groups and standalone contract tests so test discovery cannot silently report zero tests. Before the commit, the revised commands passed locally: 16 Django app tests, 9 standalone tests with one CI-only PostgreSQL readiness test skipped, and no pending migrations.
