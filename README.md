# CRM Studio

Status: design approved; implementation not yet verified. Configurable hybrid CRM for shared SaaS and dedicated installations. Salesforce is a feature benchmark, not a code or UI source.

## ADR-001: Python-first modular monolith
Django + DRF, PostgreSQL, Next.js/TypeScript, Celery/Redis, S3-compatible storage; pgvector optional. Prefer modular monolith over microservices to reduce deployment cost and distributed failure modes. Shared SaaS uses tenant-scoped records, composite tenant constraints, explicit authorization and PostgreSQL RLS as defense in depth; dedicated installations use separate database and storage. API, worker and UI are independently deployable. Workers consume durable outbox events with idempotency keys, retries and dead-letter handling. AI uses permission-checked application services, not direct database writes. Initial capacity target (unverified): 10 tenants, 20 concurrent users, 100k records per tenant; benchmark before commercial claims. Provider outages degrade optional integrations; database outage fails closed. Extract services only when measured scaling or isolation requires it.

## Scope
Sales: leads, accounts, contacts, opportunities, activities, forecasting, territories. Marketing: campaigns, segments, consent. Service: cases, SLAs, knowledge. Commerce: catalog, quotes, orders, invoices. Platform: custom objects/fields/layouts, relationships, workflow, approvals, reports, dashboards, search, notifications, audit, sharing, RBAC, white label, entitlements, provisioning, APIs/webhooks, integrations, AI actions, customer portal, accessibility, localization, currency/time zones. Operations: backups, restore, observability, upgrades, incident response.

## Data lifecycle
Stage imports; map fields and external IDs; validate types and tenant relationships; preview and deduplicate; insert/update/upsert with idempotency, row errors, resumable batches and reconciliation. Preserve source identifiers and relationship mapping. Export with authorization and spreadsheet injection protection. Soft delete, restore, archive, retention and legal holds; separately authorized purge of related files, caches, indexes and embeddings; backup expiry and restore-time deletion replay. Define cascade/restrict semantics per relationship. Migrations use expand/backfill/contract with tested recovery; no destructive schema changes without backup and approval. Audit events minimize personal data.

## Implementation ledger (planned)
1. Foundation: backend/pyproject.toml, backend/config/, backend/tests/test_health.py, compose.yaml, .env.example, .gitignore. Test health endpoint and configuration; run pytest and docker compose config. No secrets. 
2. Identity: backend/apps/identity/, backend/apps/tenancy/, tests/test_isolation.py. Test cross-tenant read/write denial, membership, roles, RLS with non-owner DB role; run PostgreSQL integration tests. Rollback: compatible migrations only.
3. CRM: backend/apps/crm/, tests/test_lead_conversion.py. Test atomic conversion, ownership, pipeline transitions and CRUD permissions.
4. Data: backend/apps/data_lifecycle/, tests/test_import.py and test_deletion.py. Test dry run, retries, duplicates, reconciliation, restore, purge and legal hold.
5. Configuration and workflows: backend/apps/configuration/, backend/apps/workflows/. Test schema versioning, approvals, idempotent events and retries.
6. UI: frontend/, frontend/e2e/. Test login, lead-to-deal, import and recovery using Playwright.
7. Service, marketing, commerce, reporting, integrations and AI: separate domain apps; acceptance tests per module, permission and audit checks.
8. Commercial and release: tenant provisioning, entitlements, deployment, backup restore drill, security review, load tests and live smoke checks.

Each behavior change starts with a failing test; each milestone has fresh verification and review. Free hosting is a demo target, not a commercial SLA. Hosting provider, legal retention policy, license and production capacity remain unresolved. Public repository: synthetic data only.

## References
- https://www.salesforce.com/sales/cloud/guide/
- https://help.salesforce.com/s/articleView?id=xcloud.import_which_data_import_tool.htm&language=en_US&type=5
- https://help.salesforce.com/s/articleView?id=sf.data_quality.htm&language=en_US&type=5
- https://help.salesforce.com/s/articleView?id=000387294&language=en_US&type=1
