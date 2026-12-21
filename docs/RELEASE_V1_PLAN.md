# Customer-ready v1: first complete journey

Goal: a new tenant can onboard a teammate, work a lead into an opportunity, and use AI to prepare an approved follow-up while manual paths remain available.

## Build sequence and gates

1. **Tenant onboarding:** one-time member invitations for new and existing accounts, password validation, revocation and expiry. Tests: admin-only issue, tenant isolation, accept once, invalid/expired token, existing-user identity check. Initial delivery is an admin-copied link; configured email delivery and abuse controls are release gates.
2. **Daily lead-to-deal flow:** dedicated lead and opportunity details, owner/assignee, linked activities and tasks, clear conversion choices. Tests: browser journey and tenant/role denials.
3. **AI assistance:** permission-aware proposal and approval in that journey, visible source data, action and failure audit, provider choice, manual equivalent. Tests: invalid model output, changed records, replay, outage, and privacy boundary.
4. **Release foundation:** staging deployment, HTTPS, secrets, backups and restore drill, monitoring, rate limits, migration and rollback checks, accessibility and load checks. Release only after full journey and security gates pass.

## Progress on 19 December 2026

- Step 1 in development: admin-issued, one-time member invitations now support new and existing accounts, expiry, revocation and password validation. Members can change passwords and revoke their browser sessions. The admin copies a link manually. Email delivery, rate limits, verified email ownership, account recovery and production role review remain release gates.
- Step 2 in development: the lead conversion screen now shows account and opportunity choices before the user submits. The conversion API is covered by tenant and idempotency tests. Dedicated record pages, owner/assignee and browser journey checks remain.
- The CI workflow now names every Django app test group and also runs standalone contract tests. Staging, browser journey and recovery checks remain separate release gates.
- Step 3 in development: lead follow-up planning now records tenant-scoped, actor-visible events for plans, provider or validation failures, approvals, rejected applies and replays. The history omits raw prompts. It does not yet cover briefings, external providers or a full administrative audit.

No production deployment is authorized by this plan.
